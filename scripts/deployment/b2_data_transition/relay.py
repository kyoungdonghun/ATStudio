"""WI057. Private adapter. Caller pins identities and configuration and holds an uninterrupted fence."""
import io
import json
import os
import re
import stat
import subprocess
import threading

if __package__:
    from . import guard, shadow
else:
    import guard
    import shadow

require = guard.require
SCHEMA_PIN = "60f3e427a26a56aa155437f141d92cb440b5255edfb6483a615fccd80261acd4"


def _relay_rows(rows, columns, baseline, limit):
    # Only a bounded, escaped projection of the pinned 43 app tables. Never interpolate row text.
    batch = bytearray(b"START TRANSACTION;\n")
    hashes = []
    for line in io.StringIO(rows):
        table, _, raw = line.rstrip("\r\n").partition("\t")
        require(table in columns and len(hashes) < baseline.rows, "PROJECTION")
        names = columns[table]
        fields = raw.split("\t", len(names))
        require(len(fields) == len(names), "PROJECTION")
        require(all(v == "NULL" or (len(v) % 2 == 0 and re.fullmatch("[0-9A-F]*",v)) for v in fields),
                "ENCODING")
        # Matches WI040's SHA2(JSON_ARRAY(HEX(CAST(... AS BINARY)), ...), 256).
        canonical = json.dumps([None if v == "NULL" else v for v in fields]).encode()
        hashes.append(table + "\t" + guard.sha(canonical))
        names_sql = ",".join(f"`{name}`" for name in names)
        values = ",".join("NULL" if v == "NULL" else f"CONVERT(X'{v}' USING utf8mb4)" for v in fields)
        statement = f"INSERT INTO `{table}` ({names_sql}) VALUES ({values});\n".encode()
        require(len(batch) + len(statement) + 8 <= limit, "INPUT_LIMIT")
        batch.extend(statement)
    require(len(hashes) == baseline.rows and guard.sha("\n".join(sorted(hashes)).encode()) == baseline.commitment,
            "PROJECTION")
    batch.extend(b"COMMIT;\n")
    return bytes(batch)


def _extract(q, expected, ddl, limit):
    order = re.findall(r"^CREATE TABLE ([a-z0-9_]+)$", ddl.decode(), re.M)
    require(tuple(sorted(order)) == expected.baseline.tables, "ORDER")
    columns = {t: [] for t in order}
    for line in q("SELECT table_name,column_name FROM information_schema.columns "
                  "WHERE table_schema=DATABASE() ORDER BY table_name,ordinal_position;").splitlines():
        table, name = line.split("\t")
        require(table in columns and re.fullmatch("[a-z0-9_]+", name), "COLUMN")
        columns[table].append(name)
    require(all(columns.values()) and sum(map(len,columns.values())) == 520, "COLUMNS")
    statements = []
    for table, names in columns.items():
        fields = ",".join(f"HEX(CAST(`{name}` AS BINARY))" for name in names)
        statements.append(f"SELECT '{table}',{fields} FROM `{table}`;")
    return _relay_rows(q("\n".join(statements)), columns, expected.baseline, limit)


def _identity(path):
    info = path.lstat()
    require(path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode), "FILE")
    return info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _directory(path):
    info = path.lstat()
    require(path.resolve(strict=True) == path and stat.S_ISDIR(info.st_mode), "DIRECTORY")
    return info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid


class _Bound(shadow.Copy):
    """Owned endpoints only. Every inherited operation, including mysqldump, uses bounded pipes."""

    def __init__(self, *args, limit):
        super().__init__(*args)
        self.limit = limit

    def _query(self, endpoint, sql):
        if endpoint == self.source:
            require(type(sql) is str and all(s.lstrip().startswith(("SELECT ", "SHOW "))
                    for s in sql.split(";") if s.strip()), "READ")
            sql = "START TRANSACTION READ ONLY;\n" + sql + "\nROLLBACK;"
        else:
            require(endpoint == self.target, "ENDPOINT")
        return super()._query(endpoint, sql)

    def _run(self, command, data=b""):
        require(self.check_fence() is True, "FENCE")
        require(len(data) <= self.limit, "INPUT_LIMIT")
        require(command[0] in (self.mysql, self.dump), "TOOL")
        command = [*command[:-1], "--quick", f"--max-allowed-packet={self.limit}", command[-1]]
        try:
            with subprocess.Popen(command, cwd=self.work, env=self.env, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as child:
                failed = threading.Event()

                def abort():
                    failed.set()
                    child.kill()

                def feed():
                    try:
                        with child.stdin:
                            child.stdin.write(data)
                    except OSError:
                        failed.set()

                timeout = threading.Timer(90, abort)
                writer = threading.Thread(target=feed)
                try:
                    timeout.start()
                    writer.start()
                    output = child.stdout.read(self.limit+1)
                    require(len(output) <= self.limit, "OUTPUT_LIMIT")
                    code = child.wait()
                finally:
                    timeout.cancel()
                    if child.poll() is None:
                        child.kill()
                    child.wait()
                    if writer.ident is not None:
                        writer.join()
                require(not failed.is_set() and code == 0, "CLIENT_UNCERTAIN")
        except OSError:
            raise guard.Hold("CLIENT_UNCERTAIN") from None
        require(self.check_fence() is True, "FENCE")
        return output


class Relay:
    """Private owner API. No operator SQL, credential values, transport, activation or cleanup."""
    def __init__(self, original, owner, reader, target, schema, mysql, dump, work, authority, fence,
                 limit=16*1024**2):
        require(type(limit) is int and 1024**2 <= limit <= 32*1024**2 and limit % 1024 == 0, "LIMIT")
        require(owner.server_uuid == reader.server_uuid and
                len({original.server_uuid, owner.server_uuid, target.server_uuid}) == 3, "INSTANCE")
        paths = [x.defaults for x in (original, owner, reader, target)] + [mysql, dump]
        require(len(set(paths)) == len(paths) and all(not x.samefile(y)
                for i,x in enumerate(paths) for y in paths[:i]), "FILES")
        self._pins = {path: _identity(path) for path in paths}
        self._authority = authority
        self._fence = fence
        self._limit = limit
        self._a = _Bound(original, owner, schema, mysql, dump, work/"relay", self._gate, limit=limit)
        self._b = _Bound(reader, target, schema, mysql, dump, work/"destination", self._gate, limit=limit)
        self._dirs = {path: _directory(path) for path in (work, self._a.work, self._b.work)}
        require(not self._a.work.samefile(self._b.work), "DIRECTORY")
        self._gate()

    def _gate(self):
        require(self._authority() is True, "AUTHORITY")
        require(self._fence() is True, "FENCE")
        require(all(_directory(path) == sealed for path,sealed in self._dirs.items()), "DIRECTORY_DRIFT")
        require(not any(os.path.lexists(j.env["MYSQL_TEST_LOGIN_FILE"]) for j in (self._a,self._b)),
                "LOGIN_OVERRIDE")
        require(all(_identity(path) == sealed for path,sealed in self._pins.items()), "INPUT_DRIFT")
        return True

    def capture(self):
        return self._a.capture()

    def _reader(self):
        q = self._b.source_read
        require(q("SELECT CURRENT_ROLE();") == "NONE", "READER_ROLE")
        grants = q("SHOW GRANTS;").splitlines()
        pattern = self._a.schema
        partial = q("SELECT @@global.partial_revokes;")
        require(partial in ("0","1"), "READER_SCOPE")
        if partial == "0":
            # mysql --batch quotes backslashes in the rendered GRANT.
            pattern = pattern.replace("_", "\\\\_")
        require(len(grants) == 2 and grants[0].startswith("GRANT USAGE ON *.* TO ")
                and grants[1].startswith(f"GRANT SELECT ON `{pattern}`.* TO ")
                and all("GRANT OPTION" not in grant for grant in grants), "READER_SCOPE")

    def _compare(self, expected):
        self._reader()
        require(self.capture() == expected, "ORIGINAL_DRIFT")
        q = self._a.target_read
        require(guard.snapshot(q, False) == expected.baseline
                and shadow.next_ids(q,expected.baseline.tables) == expected.next_ids
                and self._a._settings(q) == expected.settings, "RELAY_DRIFT")
        require(self._b.capture() == expected, "READER_DRIFT")

    def _load(self, expected, ddl):
        loader = self._a
        dest = loader.target_read
        require(self.capture() == expected, "ORIGINAL_DRIFT")
        require(loader._settings(dest) == expected.settings and self._b._settings(self._b.target_read)
                == expected.settings, "SETTINGS")
        for q in (dest, self._b.target_read):
            require(q("SHOW TABLES;") == "" and q(
                "SELECT (SELECT COUNT(*) FROM information_schema.events WHERE event_schema=DATABASE()) + "
                "(SELECT COUNT(*) FROM information_schema.routines WHERE routine_schema=DATABASE());") == "0",
                "NONEMPTY")
        self._reader()
        payload = _extract(loader.source_read, expected, ddl, self._limit)
        require(self.capture() == expected, "ORIGINAL_DRIFT")
        loader._query(loader.target, ddl)
        require(guard.tables(dest, False) == expected.baseline.tables, "EMPTY_SHAPE")
        loader._query(loader.target, payload)
        size = len(payload)
        del payload
        require(guard.snapshot(dest, False) == expected.baseline, "RELAY_DRIFT")
        corrections = []
        for actual, prior in zip(shadow.next_ids(dest,expected.baseline.tables),expected.next_ids,strict=True):
            table, column, counter = actual.split("\t")
            prev = prior.split("\t")
            require(prev[:2] == [table,column] and int(counter) <= int(prev[2]), "NEXT_HIGH")
            if counter != prev[2]:
                corrections.append(f"ALTER TABLE `{table}` AUTO_INCREMENT={int(prev[2])};")
        if corrections:
            loader._query(loader.target, "\n".join(corrections))
        self._compare(expected)
        return size, len(corrections)

    def migrate_once(self, expected, ddl, migrations, ledger):
        require(ledger == guard.HEADER and type(ddl) is bytes and guard.sha(ddl) == SCHEMA_PIN, "PRISTINE")
        self._gate()
        self._a._claim()
        outcome = self._load(expected, ddl)
        self._b.migrate_once(expected, migrations, ledger, ddl)
        self.verify(expected, ledger)
        return outcome

    def verify(self, expected, ledger, members=()):
        self._compare(expected)
        self._b.verify(expected, ledger, members)
        self._gate()
