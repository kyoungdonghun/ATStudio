"""WI021 offline only. Render a finite calendar and uncommissioned B2 candidates."""
import argparse
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
import ipaddress
import json
import math
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
BACKUP = HERE.parent
sys.path[:0] = [str(BACKUP), str(BACKUP.parent)]

import b2_nginx as site
from backup_protocol import digest, encoded, exact_id, require, timestamp
import daily_receipt as previous
from daily_windows import GRACE
import online_capture as online
import online_scheduled_dispatch as schedule


EXAMPLE = date(2026, 12, 13)
BYTE_LIMIT = 12_000_000_000
JAR = "ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75"
RELEASE = "91476bd94b8a05fd8c316bb750471700864e3741b8bff4f665e8ba8d499930d6"
SCHEMA = BACKUP.parents[2] / "src/main/resources/schema.sql"
SCHEMA_SHA = "582e467cb43f5bdc356eb7d4709facf6d5e81f2f6b1051a3aef97dcd71705eca"
DRY_ONLY = "WI-20261212-ATS-021/SYNTHETIC-ONLY"
PREFIX = "/.well-known/atstudio-backup-pilot/"
LIMITS = dict(seconds=1800, source_bytes=11_800_000_000, dump_bytes=64 * 2**20,
              metadata_bytes=32 * 2**20, retrieval_bytes=11_990_000_000,
              upload_kib=32768, download_kib=32768, temp_bytes=512 * 2**20,
              cache_bytes=768 * 2**20, max_entries=12000)
B2_MODE = {
    "app.listening.enabled": False, "app.listening.pilot-enabled": False,
    "app.auth.password-login.enabled": True, "app.consent.policy.bind-at-signup": True,
    "app.background-tasks.enabled": True, "app.background-tasks.audio-only": False,
    "app.background-tasks.capture-control-only": False, "app.audio.worker-enabled": True,
    "app.storage.capture-control-enabled": True, "app.bootstrap.test-users.enabled": False,
    "app.mail.transport": "smtp", "app.mail.smtp-external-delivery": True,
    "spring.mail.properties.mail.smtp.auth": True, "app.mail.billing.enabled": True,
    "app.mail.billing.dispatch-enabled": True, "spring.sql.init.mode": "never",
    "spring.jpa.hibernate.ddl-auto": "validate",
}


def envelope(files, size):
    """Same admission estimate as daily_native/observe.py. Caller supplies actual counts later."""
    require(type(files) is int and type(size) is int and 0 < files <= LIMITS["max_entries"]
            and 0 < size < LIMITS["source_bytes"], "SOURCE_BOUND")
    estimate = math.ceil((files + 3) * .865 + 2 * size / (32768 * 1024) + 360)
    require(estimate <= 1650, "TIME_BOUND")
    return estimate


def check_release(state, expected_repository_id, start, exported_at, known_snapshots):
    """Additional checks before daily_packet projects the state down to a PC receipt."""
    # clean_state omits repository IDs, so this must run against a claim-bound config.
    require(state["last_good"]["repository_id"] == exact_id(expected_repository_id),
            "REPOSITORY_MISMATCH")
    require(start <= timestamp(state["updated_at"]) < start + 1740
            and timestamp(state["updated_at"]) <= timestamp(exported_at) <= start + 1800,
            "RELEASE_WINDOW")
    snapshot = exact_id(state["snapshot_id"])
    require(snapshot not in known_snapshots, "SNAPSHOT_REUSED")
    return snapshot


def tables():
    raw = SCHEMA.read_bytes()
    require(digest(raw) == SCHEMA_SHA, "WI020_SCHEMA_DRIFT")
    source = raw.decode("utf8")
    names = sorted(re.findall(r"^CREATE TABLE (\w+)", source, re.M))
    require(len(set(names)) == len(names) == 52, "B2_SCHEMA")
    return names


@dataclass(frozen=True)
class Plan:
    first: date = EXAMPLE

    def __post_init__(self):
        require(type(self.first) is date and EXAMPLE <= self.first <= date.max - timedelta(days=6),
                "SUCCESSOR_DATES")

    @property
    def days(self):
        return tuple(self.first + timedelta(days=i) for i in range(7))

    @property
    def name(self):
        return "ats-pilot-" + self.first.strftime("%Y%m%d")

    @property
    def prefix(self):
        return PREFIX + self.name + "/"

    @property
    def names(self):
        return ("probe", *(day.isoformat() + ".json" for day in self.days))

    @property
    def probe(self):
        return ("ATSMON2 " + self.name + "\n").encode("ascii")

    def start(self, day):
        require(day in self.days, "SUCCESSOR_DAY")
        return datetime.combine(day, time(3), previous.KST)

    def window(self, day):
        start = self.start(day).timestamp()
        return start, start + 1800

    def due(self, day):
        return self.window(day)[1] + GRACE

    def policy(self, config, pins):
        """Only bind synthetic fixtures. Never issue approval or native cost evidence."""
        require(encoded(config.get("successor_fixture")) == encoded(self.binding()) and
                not {"approval_ref", "scenario", "cost_proof", "daily_release_history"} & config.keys() and
                config.get("target_host") == "synthetic", "NO_LIVE_AUTHORITY")
        require(config["online"]["tables"] == tables(), "TABLE_SET_DRIFT")
        limits = config["limits"]
        require(all(type(limits[k]) is int and limits[k] == v for k, v in LIMITS.items())
                and sum(limits[k] for k in ("source_bytes", "dump_bytes", "metadata_bytes"))
                <= BYTE_LIMIT and limits["retrieval_bytes"] <= BYTE_LIMIT, "DAILY_BOUND")
        return schedule.make_daily_policy(self.name, self.first.isoformat(), config, pins)

    def binding(self):
        return {"approval_ref": DRY_ONLY, "policy": self.name, "jar_sha256": JAR,
                "wi020_manifest_sha256": RELEASE, "tables_sha256": digest(encoded(tables())),
                "schema_sha256": SCHEMA_SHA, "prune": False, "live": False}

    def preflight(self, config, pins, policy, day, now, proof, baseline, completed):
        """Offline B2 evidence contract, independent of the old listening-mode fixture."""
        require(encoded(self.policy(config, pins)) == encoded(policy), "STALE_POLICY")
        run, start, _ = schedule.window(policy, now)
        require(start == self.window(day)[0] and proof["run"] == run and
                proof["policy_sha256"] == digest(encoded(policy)) and
                start <= proof["observed_at"] <= now, "STALE_PREFLIGHT")
        require(encoded(proof["mode"]) == encoded(B2_MODE) and
                encoded(proof["release"]) == encoded(self.binding()) and
                proof["services_sha256"] == exact_id(config["synthetic_services_sha256"])
                and proof["b2_marker"] is True and proof["toss_mode"] == "TEST"
                and proof["capture_quiescent"] is True and proof["independent_history"] is True
                and proof["exclusive_writer"] is True, "B2_REQUIRED")
        self.inventory(baseline, completed, proof["snapshots"], self.days.index(day))
        return envelope(proof["files"], proof["bytes"])

    def inventory(self, baseline, completed, current, count):
        require(0 <= count <= 7 and set(completed) == set(self.days[:count]), "DAILY_HISTORY_GAP")
        expected = [exact_id(s) for s in (*baseline, *completed.values())]
        require(len(baseline) == 14 and len(expected) == len(set(expected)) == len(current)
                and set(current) == set(expected), "SNAPSHOT_INVENTORY")

    def timer(self):
        # The existing worker and its TriggeredBy check share one canonical unit name.
        # A future native change must reconcile and preserve the elapsed timer first.
        rows = ["[Unit]", "Description=ATStudio rehearsal " + self.name,
                "ConditionPathExists=/var/lib/atstudio-backup/" + self.name + "/armed.json",
                "[Timer]", "Unit=atstudio-daily-backup.service", "Persistent=false", "AccuracySec=1s"]
        rows.extend(f"OnCalendar={d} 03:00:00 Asia/Seoul" for d in self.days)
        return "\n".join(rows) + "\n"

    def report(self):
        # No environment, enrollment, credentials, network, native task or service access.
        config = dict(target_host="synthetic", successor_fixture=self.binding(),
                      cost_model=online.DAILY_COST_MODEL, online={"tables": tables()},
                      limits=LIMITS)
        policy = self.policy(config, {"fixture": digest(encoded(self.binding()))})
        rows = []
        for day in self.days:
            start, deadline = self.window(day)
            run, actual, end = schedule.window(policy, start)
            require((actual, end, deadline) == (start, start + 1740, start + 1800), "WINDOW_DRIFT")
            rows.append(dict(day=str(day), run_id=run, sequence=len(rows) + 1,
                             start=self.start(day).isoformat(), dispatch_before="03:29",
                             publish_by="03:30", check_from="03:35"))
        return dict(status="OFFLINE_ONLY", armed=False, binding=self.binding(),
                    limits=dict(LIMITS), source_size_strictly_below_limit=True, max_estimate_seconds=1650,
                    b2_required=dict(B2_MODE), prior_snapshot_count=14, final_snapshot_count=21,
                    dates=rows, budget=policy["budget"], start_grace_seconds=policy["start_grace_seconds"],
                    timer_draft=self.timer(), windows_draft=dict(
                        name="ATStudio - Daily Backup Monitor " + self.first.strftime("%Y%m%d"),
                        private_folder="daily-monitor-" + self.first.strftime("%Y%m%d"),
                        enabled=False, at_logon=True, principal="Interactive/Limited",
                        runner="pythonw.exe", child_creation_flags="CREATE_NO_WINDOW",
                        disable_own_task_when_finished=True, execution_limit="PT12M",
                        start=(self.start(self.first) + timedelta(seconds=1800 + GRACE)).isoformat(),
                        start_when_available=True, interval="PT5M", wake=False, overlap="IgnoreNew",
                        stop_after="seven terminal outcomes", unresolved_retry_seconds=3600, max_polls=8),
                    probe=self.probe.decode("ascii"), routes=[self.prefix + n for n in self.names],
                    nginx_draft=monitor_blocks(self, "__PINNED_MONITOR_IPV4__"))


def monitor_blocks(plan, peer):
    """One exact GET/HEAD block per file. Keep the new verifier separate from both spools."""
    if peer != "__PINNED_MONITOR_IPV4__":
        parsed = ipaddress.IPv4Address(peer)
        require(str(parsed) == peer and parsed.is_global and not parsed.is_multicast, "PC_IPV4")
    return "".join(f"""    location = {plan.prefix}{name} {{
        limit_except GET {{ deny all; }}
        satisfy all;
        allow {peer};
        deny all;
        auth_basic "ATStudio backup monitor";
        auth_basic_user_file {site.RECEIPTS}/{plan.name}.passwd;
        add_header Cache-Control "private, no-store" always;
        default_type application/octet-stream;
        alias {site.RECEIPTS}/{plan.name}/{name};
    }}
""" for name in plan.names)


def render_b2(plan, active_site, http_config, proxy_config, pinned_peer):
    """Private, in memory only. Keep the original B2 renderer's three digest gates."""
    candidate = site.render_candidate(active_site, http_config, proxy_config).decode("utf8")
    historical = site._monitor_fragment(active_site.decode("utf8"))
    require(candidate.count(historical) == 1 and candidate.count(PREFIX) == 8 and
            historical.count(f"        allow {pinned_peer};\n") == 8, "OLD_MONITOR_DRIFT")
    before, _, after = candidate.partition(historical)
    return (before + historical + monitor_blocks(plan, pinned_peer) + after).encode("utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first", type=date.fromisoformat, default=EXAMPLE)
    print(json.dumps(Plan(parser.parse_args().first).report(), indent=2))
