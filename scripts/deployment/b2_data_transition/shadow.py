"""One fenced B1 copy into an empty, dedicated second MySQL. No CLI or activation."""
from dataclasses import dataclass
import os
from pathlib import Path
import re
import subprocess
import uuid

if __package__:
    from . import guard
else:
    import guard

require = guard.require
LIMIT = 128 * 1024 * 1024


@dataclass(frozen=True, repr=False)
class Endpoint:
    defaults: Path
    server_uuid: str


@dataclass(frozen=True, repr=False)
class Capture:
    baseline: guard.Baseline
    next_ids: tuple[str, ...]
    settings: str


def next_ids(q, originals):
    # MySQL 8 caches table statistics for a day by default. Every query uses expiry=0.
    sql = """SELECT c.table_name,c.column_name,COALESCE(t.auto_increment,0)
        FROM information_schema.columns c JOIN information_schema.tables t
        ON t.table_schema=c.table_schema AND t.table_name=c.table_name
        WHERE c.table_schema=DATABASE() AND c.extra LIKE '%auto_increment%'
        ORDER BY c.table_name;"""
    lines = q(sql).splitlines()
    selected = tuple(row for row in lines if row.split("\t")[0] in originals)
    require(all(re.fullmatch(r"[a-z0-9_]+\t[a-z0-9_]+\t[1-9][0-9]{0,19}", row)
                for row in selected), "NEXT_FORMAT")
    require(len(selected) == 38 and len(set(row.split("\t")[0] for row in selected)) == len(selected),
            "NEXT_COLUMNS")
    return selected


class Copy:
    """Owner supplies pinned binaries, private endpoint files, exclusive claim dir and fence check."""

    def __init__(self, source: Endpoint, target: Endpoint, schema: str, mysql: Path, dump: Path,
                 work: Path, check_fence):
        require(re.fullmatch("[a-z][a-z0-9_]{0,62}", schema)
                and schema not in ("mysql", "performance_schema", "information_schema", "sys"), "DATABASE")
        require(source.server_uuid != target.server_uuid and
                not source.defaults.samefile(target.defaults), "SAME_INSTANCE")
        for endpoint in (source, target):
            require(str(uuid.UUID(endpoint.server_uuid)) == endpoint.server_uuid, "UUID")
        for p in (mysql, dump, work, source.defaults, target.defaults):
            require(p.is_absolute() and p.resolve(strict=True) == p, "PATH")
        self.source, self.target, self.schema = source, target, schema
        self.mysql, self.dump, self.work, self.check_fence = mysql, dump, work, check_fence
        self.env = {"MYSQL_TEST_LOGIN_FILE": str(work / "unused-login-path"), "HOME": str(work)}
        require(not os.path.lexists(self.env["MYSQL_TEST_LOGIN_FILE"]), "LOGIN_OVERRIDE")
        if os.name == "nt":
            self.env["SystemRoot"] = os.environ["SystemRoot"]

    def _run(self, command, data=b""):
        try:
            result = subprocess.run(command, input=data, env=self.env, cwd=self.work, capture_output=True, timeout=90)
        except (OSError, subprocess.TimeoutExpired):
            raise guard.Hold("CLIENT_UNCERTAIN") from None
        require(result.returncode == 0 and len(result.stdout) <= LIMIT, "CLIENT_OR_SIZE")
        return result.stdout

    def _query(self, endpoint, sql):
        # Guard each connection itself, including the connection applying the dump and each DDL.
        assertion = (
            "SET SESSION information_schema_stats_expiry=0, time_zone='+00:00';"
            f"SET @target_check=IF(@@server_uuid='{endpoint.server_uuid}' AND BINARY DATABASE()='{self.schema}',"
            "'DO 0','TARGET_MISMATCH');PREPARE verified FROM @target_check;EXECUTE verified;"
            "DEALLOCATE PREPARE verified;\n")
        command = [self.mysql, f"--defaults-file={endpoint.defaults}", "--batch", "--skip-column-names",
                   "--default-character-set=utf8mb4", "--binary-mode", "--skip-reconnect",
                   "--skip-force", "--local-infile=0", "--connect-timeout=3", self.schema]
        return self._run(command, assertion.encode() + (sql if type(sql) is bytes else sql.encode())
                         ).decode("utf-8").rstrip("\r\n")

    def source_read(self, sql):
        require(type(sql) is str and sql.startswith(("SELECT ", "SHOW ")), "QUERY")
        return self._query(self.source, sql)

    def target_read(self, sql):
        require(type(sql) is str and sql.startswith(("SELECT ", "SHOW ")), "QUERY")
        return self._query(self.target, sql)

    @staticmethod
    def _settings(q):
        result = q("SELECT @@version,@@global.time_zone,@@system_time_zone,@@session.time_zone,"
                   "@@lower_case_table_names,@@auto_increment_increment,@@auto_increment_offset,"
                   "@@sql_mode,@@character_set_database,@@collation_database,@@foreign_key_checks,"
                   "@@information_schema_stats_expiry,@@explicit_defaults_for_timestamp,"
                   "@@default_storage_engine;")
        fields = result.split("\t")
        require(len(fields) == 14 and fields[0].startswith("8.0.") and fields[3] == "+00:00"
                and fields[5:7] == ["1", "1"] and fields[10:12] == ["1", "0"]
                and fields[13] == "InnoDB", "MYSQL_SETTINGS")
        return result

    def capture(self):
        require(self.check_fence() is True, "FENCE")
        q = self.source_read
        baseline = guard.snapshot(q, False)
        return Capture(baseline, next_ids(q, baseline.tables), self._settings(q))

    def verify(self, expected, ledger, member_ids=()):
        require(self.capture() == expected, "SOURCE_DRIFT")
        q = self.target_read
        require(self._settings(q) == expected.settings, "MYSQL_DRIFT")
        guard.compare(q, expected.baseline, ledger, member_ids)
        require(next_ids(q, expected.baseline.tables) == expected.next_ids, "NEXT_DRIFT")
        require(self.check_fence() is True, "FENCE")

    def _claim(self):
        try:
            with (self.work / "b2-shadow.claim").open("xb") as handle:
                os.fsync(handle.fileno())
            if os.name == "posix":
                fd = os.open(self.work, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    os.fsync(fd)
                finally:
                    os.close(fd)
        except OSError:
            raise guard.Hold("CLAIM") from None

    def migrate_once(self, expected: Capture, migrations: Path, ledger: bytes, original_schema: bytes) -> None:
        """No retry. On *any* exception preserve both instances and claim for reconciliation."""
        require(ledger == guard.HEADER, "AUTHORITY")
        require(guard.sha(original_schema) == "60f3e427a26a56aa155437f141d92cb440b5255edfb6483a615fccd80261acd4",
                "BASE_SQL")
        steps = []
        for name, digest in guard.STEPS:
            sql = (migrations / name).read_bytes()
            require(guard.sha(sql) == digest, "SQL_DRIFT")
            steps.append(sql)
        self._claim()
        require(self.capture() == expected, "SOURCE_DRIFT")
        dest = self.target_read
        require(self._settings(dest) == expected.settings, "MYSQL_DRIFT")
        require(dest("SHOW TABLES;") == "" and dest(
            "SELECT (SELECT COUNT(*) FROM information_schema.events WHERE event_schema=DATABASE()) + "
            "(SELECT COUNT(*) FROM information_schema.routines WHERE routine_schema=DATABASE());") == "0",
            "NONEMPTY")
        payload = self._run([self.dump, f"--defaults-file={self.source.defaults}", "--single-transaction",
            "--quick", "--hex-blob", "--no-tablespaces", "--set-gtid-purged=OFF", "--skip-lock-tables",
            "--skip-add-locks", "--skip-add-drop-table", "--skip-disable-keys", "--skip-triggers",
            "--no-create-info", "--complete-insert", "--skip-extended-insert", "--tz-utc",
            "--default-character-set=utf8mb4", self.schema])
        require(payload.count(b"\nINSERT INTO ") == expected.baseline.rows, "DUMP")
        require(self.check_fence() is True, "FENCE")
        self._query(self.target, original_schema)
        require(guard.tables(dest, False) == expected.baseline.tables, "EMPTY_SHAPE")
        require(self.check_fence() is True, "FENCE")
        self._query(self.target, payload)
        del payload
        require(guard.snapshot(dest, False) == expected.baseline, "COPY_DRIFT")
        corrections = []
        for actual, prior in zip(next_ids(dest,expected.baseline.tables), expected.next_ids, strict=True):
            table, column, counter = actual.split("\t")
            desired = prior.split("\t")
            require(desired[:2] == [table,column] and int(counter) <= int(desired[2]), "NEXT_HIGH")
            if counter != desired[2]:
                corrections.append(f"ALTER TABLE `{table}` AUTO_INCREMENT={int(desired[2])};")
        if corrections:
            require(self.check_fence() is True, "FENCE")
            self._query(self.target, "\n".join(corrections))
        require(next_ids(dest, expected.baseline.tables) == expected.next_ids, "NEXT_DRIFT")
        for ddl, count in zip(steps, (44, 46, 49, 49, 52), strict=True):
            require(self.check_fence() is True, "FENCE")
            self._query(self.target, ddl)
            require(len(dest("SHOW TABLES;").splitlines()) == count, "STEP")
            require(next_ids(dest, expected.baseline.tables) == expected.next_ids, "NEXT_DRIFT")
        self.verify(expected, ledger)
