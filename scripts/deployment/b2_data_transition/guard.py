"""Read-only B1/B2 transition checks for an isolated, single-writer operator.

Queries are supplied by the caller. No transport, DDL, activation or identity source.
Do not log SQL responses, row digests, member IDs, commitments or authority bytes.
"""
import hashlib
import json
import re
from collections.abc import Callable
from dataclasses import dataclass

Query = Callable[[str], str]
EMPTY = "0" * 64
HEADER = b"ATSTUDIO-B2-EXCLUSIONS-V1\n"
B1_DDL = "6d6ac46fb04290f5d3a642ca0c165cdb8344ce6e6e835e28954be2b51e8b0689"
B2_DDL = "40418c29ac181f8d020a4fcc46f08cf99ede9cd92ee8cc53627c8c4a7e34b78d"
STEPS = (
    ("manual-wi007-billing-mail.sql",
     "81effb9b0a89dff8b030f59d2bc5e863ee7038233b3222bb2e4b68adbd00384f"),
    ("manual-wi20261203-001-subscription-pricing.sql",
     "7801d2e3d20d11bc77a733e946eeb5af11cba1d0c8a1357d0cb5353336174eef"),
    ("manual-wi20261203-002-mail-campaigns.sql",
     "b42c3e1f6357841a9d7c4da1681a1e1eb7db1308536b8cf8afccbd5d8d0779d1"),
    ("manual-wi20261203-003-operational-mail.sql",
     "e7460ad537e07f7210291254b836492789ef4442503f50ccbed11131c0353792"),
    ("manual-wi20261212-011-b2-trial.sql",
     "8058db7b43f0e5f2003aadea116bcbdf286d2bfbd56623c7c96b8b529ffbdd72"),
)
EXTRA = frozenset((
    "billing_mail_notices", "subscription_price_changes", "subscription_price_decisions",
    "mail_campaigns", "campaign_recipients", "marketing_choices",
    "b2_trial_control", "b2_trial_members", "b2_trial_file_cleanup",
))


class Hold(ValueError):
    """A failed comparison, never a retry request."""


def require(test: object, label: str) -> None:
    if not test:
        raise Hold(label)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def strict(pairs: list[tuple[str, object]]) -> dict:
    require(len(pairs) == len(dict(pairs)), "CATALOG_DUPLICATE")
    return dict(pairs)


def ids(raw: bytes) -> tuple[int, ...]:
    """Reject aliases, invalid IDs, duplicate keys and malformed ordering."""
    require(type(raw) is bytes and 0 < len(raw) <= 16384, "CATALOG_SIZE")
    try:
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=strict)
    except (ValueError, RecursionError):
        raise Hold("CATALOG_FORMAT") from None
    require(type(obj) is dict and set(obj) == {"revision", "trackIds"}, "CATALOG_KEYS")
    require(type(obj["revision"]) is int and 0 <= obj["revision"] < 2**63, "REVISION")
    chosen = obj["trackIds"]
    require(type(chosen) is list and len(chosen) <= 1000 and
            all(type(x) is int and 0 < x < 2**63 for x in chosen)
            and chosen == sorted(set(chosen)), "CATALOG_IDS")
    return tuple(chosen)


def visible(q: Query) -> int:
    """Verify identical visibility under the B1 selection and B2 active flag."""
    row = q("SELECT HEX(setting_value) FROM site_settings "
            "WHERE BINARY setting_key='listening.catalog.v1';")
    require(re.fullmatch("[A-F0-9]{2,32768}", row) and len(row) % 2 == 0, "CATALOG")
    chosen = ids(bytes.fromhex(row))
    require(q("SELECT COUNT(*) FROM tracks WHERE is_active NOT IN (0,1) "
              "OR audio_processing_state IN ('PENDING','PROCESSING') "
              "OR pending_audio_file IS NOT NULL OR claimed_audio_file IS NOT NULL "
              "OR audio_claim_token IS NOT NULL OR (is_active=1 AND ("
              "BINARY audio_processing_state<>'READY' OR TRIM(audio_file)='' OR NOT ("
              "(stream_required=0 AND stream_audio_file IS NULL AND LOWER(RIGHT(audio_file,4))='.mp3') "
              "OR (stream_required=1 AND COALESCE(TRIM(stream_audio_file),'')<>'' "
              "AND audio_file<>stream_audio_file AND LOWER(RIGHT(stream_audio_file,4))='.mp3'))"
              "));") == "0", "TRACK_STATE")
    require(q("SELECT COUNT(*) FROM album_tracks r JOIN albums a ON a.id=r.album_id "
              "LEFT JOIN tracks t ON t.id=r.track_id WHERE a.is_active=1 AND "
              "(t.id IS NULL OR t.is_active<>1);") == "0", "ALBUM_CONTENT")
    require(q("SELECT COUNT(*) FROM storage_mutations WHERE state<>'DONE';") == "0",
            "STORAGE_PENDING")
    active = q("SELECT id FROM tracks WHERE is_active=1 ORDER BY id;").splitlines()
    require(active == list(map(str, chosen)) and 221 not in chosen, "VISIBILITY_CHANGE")
    return len(chosen)


@dataclass(frozen=True, repr=False)
class Baseline:
    tables: tuple[str, ...]
    commitment: str
    rows: int
    published: int


def tables(q: Query, b2: bool) -> tuple[str, ...]:
    """Check normalized SHOW CREATE TABLE output and reject extra schema behavior."""
    require(q("SELECT (SELECT COUNT(*) FROM information_schema.triggers "
              "WHERE trigger_schema=DATABASE())+(SELECT COUNT(*) FROM information_schema.events "
              "WHERE event_schema=DATABASE())+(SELECT COUNT(*) FROM information_schema.routines "
              "WHERE routine_schema=DATABASE());") == "0", "SCHEMA_HOOKS")
    names = tuple(sorted(q("SHOW TABLES;").splitlines()))
    require(len(names) == len(set(names)) == (52 if b2 else 43)
            and all(re.fullmatch("[a-z_0-9]+", x) for x in names), "SCHEMA_SET")
    ddl = q("".join(f"SHOW CREATE TABLE {t};\n" for t in names)).replace("\r\n", "\n")
    normal = re.sub(r"(?<=ENGINE=InnoDB) AUTO_INCREMENT=[0-9]+", "", ddl)
    require(sha(normal.encode()) == (B2_DDL if b2 else B1_DDL), "DDL_DRIFT")
    return names


def snapshot(q: Query, b2: bool) -> Baseline:
    """Compare all values in the original tables without returning their contents."""
    schema = tables(q, b2)
    prior = tuple(t for t in schema if t not in EXTRA)
    require(len(prior) == 43, "SOURCE_TABLES")
    columns = {t: [] for t in prior}
    for line in q("SELECT table_name,column_name FROM information_schema.columns "
                  "WHERE table_schema=DATABASE() ORDER BY table_name,ordinal_position;").splitlines():
        table, column = line.split("\t")
        require(table in schema and re.fullmatch("[a-z_0-9]+", column), "COLUMN")
        if table in columns:
            columns[table].append(column)
    require(all(columns.values()) and sum(map(len, columns.values())) == 520, "SOURCE_COLUMNS")
    statements = []
    for table, names in columns.items():
        values = ",".join(f"HEX(CAST(`{name}` AS BINARY))" for name in names)
        statements.append(f"SELECT '{table}',SHA2(JSON_ARRAY({values}),256) FROM {table};")
    counts = q(" UNION ALL ".join(f"SELECT '{t}',COUNT(*) FROM {t}" for t in prior)
               + ";").splitlines()
    require(len(counts) == 43 and all(re.fullmatch("[a-z_0-9]+\t[0-9]{1,6}", r) for r in counts)
            and sum(int(r.split("\t")[1]) for r in counts) <= 500000, "ROW_LIMIT")
    rows = q("\n".join(statements)).splitlines()
    require(len(rows) <= 500000 and all(re.fullmatch("[a-z_0-9]+\t[a-f0-9]{64}", r)
                                       for r in rows), "ROW_LIMIT_OR_FORMAT")
    by_table = dict.fromkeys(prior, 0)
    for line in rows:
        by_table[line.split("\t")[0]] += 1
    require(sorted(counts) == sorted(f"{t}\t{n}" for t, n in by_table.items()), "ROW_COUNT")
    return Baseline(prior, sha("\n".join(sorted(rows)).encode()), len(rows), visible(q))


def compare(q: Query, previous: Baseline, ledger: bytes, member_ids: tuple[int, ...] = ()) -> None:
    """Compare a migrated, unexposed B2 candidate before or after guarded enrollment."""
    require(previous == snapshot(q, True), "RETAINED_DATA_CHANGED")
    for table in EXTRA - {"b2_trial_control", "b2_trial_members"}:
        require(q(f"SELECT COUNT(*) FROM {table};") == "0", "B2_EARLY_WRITES")
    head = q("SELECT id,erasure_head,closed_at IS NULL FROM b2_trial_control;")
    require(type(member_ids) is tuple, "ROSTER")
    if not member_ids:
        require(ledger == HEADER and head == "1\t" + EMPTY + "\t1"
                and q("SELECT COUNT(*) FROM b2_trial_members;") == "0", "NOT_PRISTINE")
        return
    require(len(member_ids) == 30 and all(type(i) is int and 0 < i < 2**63 for i in member_ids)
            and sorted(set(member_ids)) == list(member_ids), "ROSTER")
    seal = re.fullmatch(re.escape(HEADER) + rb"(PILOT:[0-9a-f]{64}) ([0-9a-f]{64})\n", ledger)
    require(seal and sha(EMPTY.encode() + b":" + seal[1]) == seal[2].decode()
            and head == "1\t" + seal[2].decode() + "\t1", "SEAL")
    require(q("SELECT COUNT(*) FROM b2_trial_members;") == "30", "MEMBER_COUNT")
    matches = q("""SELECT m.user_id FROM b2_trial_members m
       JOIN users u ON u.id=m.user_id
       JOIN user_subscriptions s ON s.id=m.pilot_grant_id AND s.user_id=m.user_id
       JOIN subscriptions p ON p.id=s.subscription_id AND p.id=m.pilot_plan_id
       WHERE BINARY m.source='PILOT' AND m.accepted_at IS NULL
       AND REGEXP_LIKE(m.trial_key,'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$','c')
       AND u.role='USER' AND u.is_deleted=0 AND u.is_verified=1 AND u.password IS NOT NULL
       AND u.user_type='INDIVIDUAL' AND p.user_type='INDIVIDUAL' AND p.is_active=1
       AND s.status='CANCELLED' AND s.billing_cycle='MONTHLY'
       AND s.pending_subscription_id IS NULL AND s.pending_billing_cycle IS NULL
       AND m.terms_version IS NULL AND m.privacy_version IS NULL AND m.closing_at IS NULL
       AND m.pilot_started_at=s.started_at AND s.started_at='2026-11-23'
       AND m.pilot_expires_at=s.expires_at AND s.expires_at='2026-12-22'
       AND m.pilot_quota=p.download_per_day AND p.download_per_day=5
       ORDER BY m.user_id;""").splitlines()
    require(matches == list(map(str, member_ids)), "ENROLLMENT")


def backout_check(q: Query, previous: Baseline, ledger: bytes, claimed: bool) -> None:
    """Check intact B1 source only. No trigger for rollback, even before a seal."""
    require(claimed is False and ledger == HEADER, "RECONCILIATION_REQUIRED")
    require(previous == snapshot(q, False), "B1_CHANGED")
