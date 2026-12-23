"""Projection of an independently reviewed, frozen and already closed local copy."""
from hashlib import sha256
from pathlib import Path
import json
import os
import re
import shutil
import subprocess

SOURCE = "ats11b_closed"
TARGET = "ats11b_sales"
CONTROL = "ats11b_control"
RELEASE = "ats-local-11c-20261220"
FFMPEG = (Path(os.environ["LOCALAPPDATA"]) / "ATStudio/tools/ffmpeg-128k-20260909/unpacked"
          / "ffmpeg-9.0.1-essentials_build/bin/ffmpeg.exe") if os.name=="nt" else Path("/usr/bin/ffmpeg")
COPY = ("users","subscriptions","tags","tracks","notices","track_tags","likes",
        "notice_attachments","albums","album_tracks","album_likes","site_settings")
# Independent disposition of every destination table, including the sales extensions.
EXCLUDED = frozenset("""
    social_accounts user_consents user_subscriptions company_certifications
    company_certification_documents company_certification_audit_logs playlists
    whitelist_channels whitelist_export_batches whitelist_export_items questions
    playlist_tracks track_downloads licenses billing_agreements payment_orders
    subscription_payments payment_settlement_import_attempts payment_settlements
    payment_refunds payment_entitlement_corrections payment_reconciliation_incidents
    payment_receipts payment_operation_audit_logs answers question_attachments
    email_verification_tokens password_reset_tokens admin_operation_audit_logs
    admin_subscription_corrections storage_mutations billing_mail_notices
    subscription_price_changes subscription_price_decisions mail_campaigns
    campaign_recipients marketing_choices b2_trial_members b2_trial_file_cleanup
    sales_order_quote sales_order_consent sales_order_period sales_order_terms
    sales_payment_period sales_license_period sales_entitlement sales_entitlement_decision
    sales_refund_case
""".split())
ZERO = "0"*64


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def inventory(sql, db):
    names = sql(f"SHOW TABLES FROM {db}").splitlines()
    need(all(re.fullmatch("[a-z_0-9]+", n) for n in names), "invalid table")
    return names


def generators(sql, db):
    # The default MySQL 8 information_schema cache survives deleted high IDs.
    return sql(f"""SET SESSION information_schema_stats_expiry=0;
        SELECT table_name,auto_increment FROM information_schema.tables
        WHERE table_schema='{db}' AND auto_increment IS NOT NULL ORDER BY 1""")


def only_tables(sql):
    schemas = f"('{SOURCE}','{TARGET}','{CONTROL}')"
    need(sql(f"""SELECT
        (SELECT COUNT(*) FROM information_schema.triggers WHERE trigger_schema IN {schemas})+
        (SELECT COUNT(*) FROM information_schema.events WHERE event_schema IN {schemas})+
        (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema IN {schemas}
           AND (table_type<>'BASE TABLE' OR engine<>'InnoDB'))""") == "0", "unexpected schema objects")


def write_once(path, digest):
    with path.open("xb") as out:
        out.write(digest.encode("ascii"))
        out.flush()
        os.fsync(out.fileno())


def matches(path, digest):
    return (path.is_file() and path.resolve() == path and path.stat().st_nlink == 1
            and path.stat().st_size == 64 and path.read_bytes() == digest.encode("ascii"))


def fingerprint(sql, db, names):
    ddl = sql("".join(f"SHOW CREATE TABLE {db}.{t};" for t in names))
    return sha256(re.sub(" AUTO_INCREMENT=[0-9]+", "", ddl).encode()).hexdigest()


def contents(sql, db, names):
    # Tagged and length-delimited row projections distinguish SQL NULL from text.
    fields = sql(f"SELECT table_name,column_name FROM information_schema.columns "
                 f"WHERE table_schema='{db}' ORDER BY ordinal_position").splitlines()
    statements = []
    for t in names:
        cols = [row.split("\t")[1] for row in fields if row.startswith(t+"\t")]
        need(cols and all(re.fullmatch("[a-z_0-9]+", col) for col in cols), "unsafe schema")
        parts = ",".join(f"HEX(CAST(`{col}` AS BINARY))" for col in cols)
        statements.append(f"SELECT '{t}',COUNT(*) FROM {db}.{t};"
                          f"SELECT SHA2(JSON_ARRAY({parts}),256) AS row_hash FROM {db}.{t} ORDER BY row_hash;")
    return sha256(sql("\n".join(statements)).encode()).hexdigest()


def file_hash(file):
    with file.open("rb") as stream:
        digest = sha256()
        for block in iter(lambda: stream.read(1024*1024), b""):
            digest.update(block)
        return digest.hexdigest()


def manifest(sql, folder, db=SOURCE):
    rows = sql(f"""USE {db};
      SELECT 'public','tracks/audio/',audio_file FROM tracks
      UNION ALL SELECT 'public','tracks/audio/',stream_audio_file FROM tracks WHERE stream_audio_file IS NOT NULL
      UNION ALL SELECT 'public','tracks/thumbnail/',thumbnail FROM tracks WHERE thumbnail IS NOT NULL
      UNION ALL SELECT 'public','albums/thumbnails/',thumbnail FROM albums WHERE thumbnail IS NOT NULL
      UNION ALL SELECT 'private','notices/attachments/',file_path FROM notice_attachments;""")
    files = {}
    folded = {}
    for row in rows.splitlines():
        kind, prefix, key = row.split("\t")
        need(key.startswith(prefix) and re.fullmatch("[A-Za-z0-9_-]+[.][A-Za-z0-9]+", key[len(prefix):]), "file key")
        path = folder / kind / key
        rel = kind+"/"+key
        need(folded.setdefault(rel.casefold(),rel)==rel, "case alias")
        if rel in files:
            continue
        need(path.resolve() == path and path.is_file() and path.stat().st_nlink == 1 and path.stat().st_size, "file")
        files[rel] = (path.stat().st_size, file_hash(path))
    seen = set()
    for kind in ("public","private"):
        base = folder/kind
        need(base.is_dir() and base.resolve()==base, "file root")
        for item in base.rglob("*"):
            need(item.resolve()==item and not item.is_symlink(), "file link")
            if not item.is_dir():
                seen.add(item.relative_to(folder).as_posix())
    need(seen == set(files), "unreviewed or aliased files")
    return files


def verify_launch(sql, root, digest):
    need(re.fullmatch("[0-9a-f]{64}", digest) and
         sql(f"SELECT id, release_id,digest,BINARY server_uuid=BINARY @@server_uuid FROM {CONTROL}.launch")
         == "1\t"+RELEASE+"\t"+digest+"\t1" and
         all(matches(root / f,digest) for f in ("reserved","receipt")), "receipt disagreement")


def check_streams(sql, root, files, linked):
    # Match the release app's stream allowlist. Retained originals include inactive tracks.
    originals = {files["public/"+key][1] for key in
                 sql(f"SELECT audio_file FROM {SOURCE}.tracks").splitlines()}
    rows = sql(f"SELECT id,stream_audio_file FROM {SOURCE}.tracks WHERE is_active=1").splitlines()
    active = {row.split("\t")[0] for row in rows}
    need(set(linked)<=active, "linked track inactive")
    checked = set()
    for row in rows:
        _, key = row.split("\t")
        need(re.fullmatch("tracks/audio/[A-Za-z0-9_-]+[.](?i:mp3)",key), "missing or unsupported stream")
        digest = files["public/"+key][1]
        need(digest not in originals, "original in stream")
        if digest not in checked:
            result = subprocess.run([str(FFMPEG),"-nostdin","-v","error","-xerror",
                                     "-protocol_whitelist","file","-f","mp3","-i",root/"source/public"/key,
                                     "-map","0:a:0","-abort_on","empty_output","-f","null","-"],
                                    timeout=30, capture_output=True)
            need(result.returncode == 0, "invalid stream content")
            checked.add(digest)


def pending_query():
    # Frozen B2 only. A charge must carry the finalization evidence written by
    # PaymentCommandTransactionService, even if a payment has since been refunded.
    # Registration without charge is exempt only from the payment row.
    # BillingAgreementApplicationService records a local reference for it.
    # Cancellation can retain the old due date, but clears any retry.
    return """SELECT
      (SELECT COUNT(*) FROM b2_trial_file_cleanup)
      +(SELECT COUNT(*) FROM storage_mutations WHERE state<>'DONE')
      +(SELECT COUNT(*) FROM billing_agreements WHERE status NOT IN ('CANCELLED','EXPIRED')
            OR billing_key_ciphertext IS NOT NULL OR billing_key_fingerprint IS NOT NULL
            OR renewal_retry_at IS NOT NULL
            OR billing_key_cleanup_started_at IS NOT NULL OR billing_key_cleanup_status<>'NONE')
      +(SELECT COUNT(*) FROM payment_orders o
          WHERE o.status NOT IN ('DONE','FAILED','CANCELLED','EXPIRED')
             OR o.order_id='' OR REGEXP_LIKE(o.order_id,'[[:space:]]')
             OR (o.billing_agreement_id IS NOT NULL AND NOT EXISTS
                 (SELECT 1 FROM billing_agreements a WHERE a.id=o.billing_agreement_id
                    AND a.user_id=o.user_id AND a.provider=o.provider))
             OR (o.user_subscription_id IS NOT NULL AND NOT EXISTS
                 (SELECT 1 FROM user_subscriptions u WHERE u.id=o.user_subscription_id AND u.user_id=o.user_id))
             OR o.processing_started_at IS NOT NULL
             OR (o.status<>'DONE' AND (o.confirmed_at IS NOT NULL OR o.pg_transaction_id IS NOT NULL))
             OR (o.status='DONE' AND
                 (BINARY o.currency<>'KRW' OR o.confirmed_at IS NULL OR o.pg_transaction_id IS NULL
                  OR o.pg_transaction_id='' OR REGEXP_LIKE(o.pg_transaction_id,'[[:space:]]')
                  OR o.billing_agreement_id IS NULL OR o.user_subscription_id IS NULL
                  OR o.failure_code IS NOT NULL OR o.failure_message IS NOT NULL
                  OR (o.purpose='BILLING_AGREEMENT' AND
                     (o.amount<>0 OR BINARY o.pg_transaction_id<>BINARY CONCAT('billing-agreement-',o.order_id)))
                  OR (o.purpose<>'BILLING_AGREEMENT' AND
                     (o.amount<=0 OR NOT EXISTS (SELECT 1 FROM subscription_payments p WHERE p.payment_order_id=o.id))))))
      +(SELECT COUNT(*) FROM subscription_payments p LEFT JOIN payment_orders o ON o.id=p.payment_order_id
          WHERE p.payment_status NOT IN ('DONE','REFUND') OR o.id IS NULL OR o.status<>'DONE'
             OR o.purpose='BILLING_AGREEMENT'
             OR p.user_id<>o.user_id OR p.provider<>o.provider OR p.subscription_id<>o.subscription_id
             OR p.amount<>o.amount OR p.billing_cycle<>o.billing_cycle
             OR NOT (p.user_subscription_id <=> o.user_subscription_id)
             OR NOT (p.billing_agreement_id <=> o.billing_agreement_id)
             OR NOT (BINARY p.pg_transaction_id <=> BINARY o.pg_transaction_id))
      +(SELECT COUNT(*) FROM payment_settlement_import_attempts WHERE state='PROCESSING')
      +(SELECT COUNT(*) FROM payment_settlements WHERE status NOT IN ('MATCHED','IGNORED'))
      +(SELECT COUNT(*) FROM payment_refunds WHERE status NOT IN ('SUCCEEDED','FAILED','CANCELLED'))
      +(SELECT COUNT(*) FROM payment_entitlement_corrections WHERE status NOT IN ('SUCCEEDED','FAILED','CANCELLED'))
      +(SELECT COUNT(*) FROM payment_reconciliation_incidents WHERE status NOT IN ('RESOLVED','IGNORED'))
      +(SELECT COUNT(*) FROM admin_subscription_corrections WHERE status NOT IN ('SUCCEEDED','FAILED','CANCELLED'))
      +(SELECT COUNT(*) FROM user_subscriptions WHERE status<>'EXPIRED' OR expires_at>CURDATE()
            OR started_at>expires_at OR pending_subscription_id IS NOT NULL OR pending_billing_cycle IS NOT NULL)
      +(SELECT COUNT(*) FROM billing_mail_notices WHERE status NOT IN ('ACCEPTED','SUPPRESSED'))
      +(SELECT COUNT(*) FROM campaign_recipients WHERE status NOT IN ('ACCEPTED','SUPPRESSED'))
      +(SELECT COUNT(*) FROM whitelist_channels WHERE status IN ('EXPORTED','REGISTERED','REMOVAL_REQUESTED'))
      +(SELECT COUNT(*) FROM subscription_price_changes)
      +(SELECT COUNT(*) FROM tracks WHERE audio_processing_state<>'READY' OR audio_claim_token IS NOT NULL
        OR pending_audio_file IS NOT NULL OR claimed_audio_file IS NOT NULL OR (stream_required AND stream_audio_file IS NULL))"""


def check_tables(src, dst):
    need(len(src)==52 and len(dst)==62 and set(src)<set(dst) and len(COPY)==12 and len(EXCLUDED)==48
         and set(COPY)<=set(src)
         and set(dst)==set(COPY) | EXCLUDED | {"sales_recording","b2_trial_control"}, "table coverage")


def transfer(sql, root, proof, inject=None):
    need(not (root/"reserved").exists() and not (root/"receipt").exists(), "already claimed")
    need(proof["instance"] == sql("SELECT @@server_uuid"), "instance mismatch")
    src, dst = inventory(sql,SOURCE), inventory(sql,TARGET)
    only_tables(sql)
    check_tables(src, dst)
    need(fingerprint(sql,SOURCE,src)==fingerprint(sql,TARGET,src)==proof["schema"]
         and fingerprint(sql,TARGET,dst)==proof["target_schema"]
         and inventory(sql,CONTROL)==["launch"]
         and fingerprint(sql,CONTROL,["launch"])==proof["control_schema"], "DDL mismatch")
    need(sql(f"SELECT id,closed_at IS NOT NULL,erasure_head FROM {SOURCE}.b2_trial_control")
         == "1\t1\t"+proof["head"] and re.fullmatch("[0-9a-f]{64}",proof["head"]) and proof["head"]!=ZERO, "closure")
    need(proof["retired"] is True and proof["reconciled"] is True, "external disposition")
    need(sql(f"""USE {SOURCE}; {pending_query()}
        +(SELECT COUNT(*) FROM b2_trial_members)
        +(SELECT COUNT(*) FROM users WHERE role<>'ADMIN' OR is_deleted OR NOT is_verified OR password IS NULL);""")
         == "0", "source pending")
    need(sql(f"SELECT id FROM {SOURCE}.users ORDER BY id").splitlines()==proof["admins"] and proof["admins"], "roster")
    need(sql(f"SELECT id FROM {SOURCE}.tracks WHERE is_active ORDER BY id").splitlines()==proof["active"], "visibility")
    need(contents(sql,SOURCE,src)==proof["source"], "review drift")
    need(sql(f"SELECT id,closed_at,erasure_head FROM {TARGET}.b2_trial_control")=="1\tNULL\t"+ZERO, "trial gate")
    need(sql("SELECT "+"+".join(f"(SELECT COUNT(*) FROM {TARGET}.{t})" for t in dst if t!="b2_trial_control")
             +f"+(SELECT COUNT(*) FROM {CONTROL}.launch)")=="0", "nonempty target")
    files = manifest(sql, root/"source")
    for key, size in [r.split("\t") for r in sql(f"SELECT file_path,file_size FROM {SOURCE}.notice_attachments").splitlines()]:
        need(files["private/"+key][0]==int(size), "attachment length")
    need(files==proof["files"], "file drift")
    tracks = sql(f"SELECT id,audio_generation,audio_file FROM {SOURCE}.tracks ORDER BY id").splitlines()
    approved = proof["recordings"]
    codes = set()
    ids = {row.split("\t")[0] for row in tracks}
    need(ids and ids==set(approved), "coverage")
    for label in ("linked","listen_only"):
        keys = proof[label]
        need(isinstance(keys,list) and len(set(keys))==len(keys) and set(keys)<=ids, "recording list")
    check_streams(sql,root,files,proof["linked"])
    register = []
    checks = [f"(SELECT COUNT(*)=0 FROM {t})" for t in sorted(EXCLUDED)]
    checks.extend([f"(SELECT COUNT(*)=1 AND SUM(id=1 AND closed_at IS NULL AND erasure_head='{ZERO}')=1 FROM b2_trial_control)",
                   f"(SELECT COUNT(*)={len(proof['admins'])} FROM users)",
                   f"""NOT EXISTS(SELECT 1 FROM users WHERE role<>'ADMIN' OR refresh_token IS NOT NULL
                       OR id NOT IN ({','.join(proof['admins'])}))"""])
    for row in tracks:
        track, generation, key = row.split("\t")
        digest = files["public/"+key][1]
        gen, original, code = approved[track]
        need((gen, original)==(generation,digest), "recording mismatch")
        if code is None:
            need(track in proof["listen_only"] and track not in proof["linked"],"linked recording missing")
            continue
        need(track not in proof["listen_only"] and re.fullmatch("[A-Z]{2}[A-Z0-9]{3}[0-9]{7}",code)
             and code not in codes, "recording")
        codes.add(code)
        register.append(f"INSERT INTO sales_recording VALUES ({track},{generation},'{digest}','{code}');")
        checks.append(f"""EXISTS(SELECT 1 FROM sales_recording WHERE track_id={track}
                      AND audio_generation={generation} AND BINARY audio_sha256='{digest}' AND BINARY isrc='{code}')""")
    checks.append(f"(SELECT COUNT(*)={len(register)} FROM sales_recording)")
    need(sql(f"SELECT COUNT(*) FROM {SOURCE}.site_settings")=="0", "no approved settings")
    seq = generators(sql,SOURCE)
    need(seq==proof["generators"], "high water")
    alterations = []
    for row in seq.splitlines():
        name, value = row.split("\t")
        need(name in src and value.isdigit(), "generator")
        alterations.append(f"ALTER TABLE {TARGET}.{name} AUTO_INCREMENT={value};")
    need(all(not (root/k).exists() for k in ("public","private")), "target roots already exist")
    launch = sha256((RELEASE+SOURCE+TARGET+CONTROL+json.dumps(proof,sort_keys=True)).encode()).hexdigest()
    write_once(root/"reserved",launch)
    sql("\n".join(alterations))
    for kind in ("public","private"):
        (root/kind).mkdir()
    for key in files:
        out = root/key
        out.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(root/"source"/key, out)
    need(manifest(sql,root)==files,"copy drift")

    # Frozen, exclusive rehearsal. No DDL below START TRANSACTION.
    commands = [f"""USE {TARGET}; CREATE TEMPORARY TABLE checks(ok INT NOT NULL CHECK(ok=1));
        SET SESSION foreign_key_checks=1;
        START TRANSACTION;
        INSERT INTO checks SELECT @@server_uuid='{proof["instance"]}' AND @@foreign_key_checks=1;
        INSERT INTO checks SELECT COUNT(*)=1 FROM {SOURCE}.b2_trial_control
            WHERE id=1 AND closed_at IS NOT NULL AND BINARY erasure_head='{proof["head"]}' FOR UPDATE;
        INSERT INTO checks SELECT COUNT(*)=1 FROM b2_trial_control WHERE id=1 AND closed_at IS NULL
            AND erasure_head='{ZERO}' FOR UPDATE;"""]
    for table in dst:
        if table != "b2_trial_control":
            commands.append(f"INSERT INTO checks SELECT COUNT(*)=0 FROM {table} FOR UPDATE;")
    columns = sql(f"SELECT table_name,column_name FROM information_schema.columns WHERE table_schema='{TARGET}' ORDER BY ordinal_position")
    # Compare the final transformed rows both in the transaction and on readback.
    # Each table's primary key is included in the match, so counts plus coverage
    # rule out extra or missing rows. Preserve every other field byte-for-byte.
    transformed = {
        "users": {"refresh_token": "b.refresh_token IS NULL"},
        "tracks": {"play_count": "b.play_count=0", "download_count": "b.download_count=0",
                   "like_count": "b.like_count=(SELECT COUNT(*) FROM likes WHERE track_id=b.id)"},
        "albums": {"like_count": "b.like_count=(SELECT COUNT(*) FROM album_likes WHERE album_id=b.id)"},
    }
    for t in COPY:
        cols = [line.split("\t")[1] for line in columns.splitlines() if line.startswith(t+"\t")]
        select = ",".join("NULL" if t=="users" and c=="refresh_token" else f"`{c}`" for c in cols)
        commands.append(f"INSERT INTO {t} SELECT {select} FROM {SOURCE}.{t};")
        rules = transformed.get(t, {})
        matching = " AND ".join(rules.get(c, f"BINARY a.`{c}` <=> BINARY b.`{c}`") for c in cols)
        checks.append(f"""(SELECT COUNT(*) FROM {t})=(SELECT COUNT(*) FROM {SOURCE}.{t})
                      AND NOT EXISTS(SELECT 1 FROM {SOURCE}.{t} a WHERE NOT EXISTS(
                          SELECT 1 FROM {t} b WHERE {matching}))""")
    commands.extend(register)
    commands.append(f"""INSERT INTO {CONTROL}.launch VALUES(1,'{RELEASE}','{launch}',@@server_uuid);
        UPDATE tracks SET play_count=0,download_count=0,like_count=(SELECT COUNT(*) FROM likes WHERE track_id=tracks.id),updated_at=updated_at;
        UPDATE albums SET like_count=(SELECT COUNT(*) FROM album_likes WHERE album_id=albums.id),updated_at=updated_at;""")
    checks.append(f"""(SELECT COUNT(*)=1 AND SUM(id=1 AND BINARY release_id='{RELEASE}'
                   AND BINARY digest='{launch}' AND BINARY server_uuid='{proof["instance"]}'
                   AND BINARY server_uuid=BINARY @@server_uuid)=1 FROM {CONTROL}.launch)""")
    # Assert all destination tables and launch identity on both sides of COMMIT.
    commands.extend(f"INSERT INTO checks SELECT {condition};" for condition in checks)
    if inject=="rollback":
        commands.append("INSERT INTO checks VALUES (0);")
    need(matches(root/"reserved",launch) and not (root/"receipt").exists(), "reservation lost")
    only_tables(sql)
    need(contents(sql,SOURCE,src)==proof["source"] and generators(sql,SOURCE)==seq,"drift before commit")
    sql("\n".join(commands)+"\nCOMMIT;")
    need(inject!="after_commit","external receipt interrupted")
    need(sql(f"USE {TARGET}; " + "".join(f"SELECT {condition};" for condition in checks)).splitlines()
         == ["1"]*len(checks), "projection readback")
    need(contents(sql,SOURCE,src)==proof["source"] and manifest(sql,root/"source")==files
         and manifest(sql,root,TARGET)==files and generators(sql,SOURCE)==seq, "drift on commit")
    high = dict(row.split("\t") for row in generators(sql,TARGET).splitlines())
    need(all(high.get(name)==value for name,value in (row.split("\t") for row in seq.splitlines())),
         "target high water")
    need(matches(root/"reserved",launch), "reservation lost")
    write_once(root/"receipt",launch)
    verify_launch(sql, root, launch)
    return launch
