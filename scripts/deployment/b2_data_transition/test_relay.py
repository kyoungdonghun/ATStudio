"""WI055. Closed synthetic relay only. No command, credential, or target inputs."""
from dataclasses import replace
import os
from pathlib import Path
import re
import runpy
import secrets
import sys
import tempfile
import time
import uuid

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "build/WI-20261213-ATS-055"
sys.path.insert(0, str(HERE))
import guard
import shadow
from test_replay import LAB, SEED, MIGRATIONS, pin, refused
from guard import require


def capture(q):
    state = guard.snapshot(q, False)
    return shadow.Capture(state, shadow.next_ids(q, state.tables), shadow.Copy._settings(q))


def extract(q, expected, ddl):
    # DDL declaration order is already parent-first. Only fixed table and validated column names.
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
    # SQL NULL arrives as NULL. All other fields, including the empty string, are ASCII hex.
    raw = q("\n".join(statements))
    require(len(raw) <= 4 * 1024**2, "FIXTURE_SIZE")
    inserts = []
    for row in raw.splitlines():
        table, *values = row.split("\t")
        require(table in columns and len(values) == len(columns[table]), "ROW")
        require(all(v == "NULL" or re.fullmatch("(?:[0-9A-F]{2})*",v) for v in values), "HEX")
        names = ",".join(f"`{name}`" for name in columns[table])
        fields = ",".join("NULL" if v == "NULL" else f"CONVERT(X'{v}' USING utf8mb4)" for v in values)
        inserts.append(f"INSERT INTO `{table}` ({names}) VALUES ({fields});")
    require(len(inserts) == expected.baseline.rows and capture(q) == expected, "SOURCE_DRIFT")
    return "\n".join(inserts)


def restore_counters(copy, expected):
    # Same low-only rule as WI049 and WI053, exclusively in the disposable relay.
    q = copy.target_read
    corrections = []
    for actual, prior in zip(shadow.next_ids(q,expected.baseline.tables), expected.next_ids, strict=True):
        table, column, counter = actual.split("\t")
        destination = prior.split("\t")
        require(destination[:2] == [table,column] and int(counter) <= int(destination[2]), "NEXT_HIGH")
        if counter != destination[2]:
            corrections.append(f"ALTER TABLE `{table}` AUTO_INCREMENT={int(destination[2])};")
    require(len(corrections) == 3, "EXPECTED_GAPS")
    copy._query(copy.target, "\n".join(corrections))
    require(capture(q) == expected, "RELAY_CHANGED")


def test():
    require(os.name == "nt" and len(sys.argv) == 1 and sys.flags.isolated and sys.flags.no_site
            and sys.dont_write_bytecode and not sys.flags.optimize, "LOCAL")
    pin(HERE / "guard.py", "59715c771d311c805d6df9ec8c2ce01d5f3b8de25a05a37bed0148bd6e1153b3")
    pin(HERE / "shadow.py", "e09342ff02080155461736f35bde75401395dac9df9fef5599a13669f2565ed5")
    pin(HERE / "test_replay.py", "f63030e8ef6022972fce7f0ae55c4721d322ce45aad7753bd4c102e597384394")
    pin(LAB / "windows_roundtrip.py", "dac12f056b3b014c16dc35fe45ddc5d308485b5161f30f3f77bbd9f1aee1c455")
    pin(SEED / "check.py", "3c092b8e406758e1e808304b2eb51fa8693fe1bce8bf120fdc4899d94c7b9400")
    ddl = (ROOT / "build/WI-20261124-ATS-012/gradle/resources/main/schema.sql").read_bytes().replace(b"\r\n", b"\n")
    require(guard.sha(ddl) == "60f3e427a26a56aa155437f141d92cb440b5255edfb6483a615fccd80261acd4", "OLD")
    seed = runpy.run_path(str(SEED / "check.py"))["fixture"]()
    sys.path.insert(0, str(LAB))
    import windows_roundtrip as lab
    OUT.mkdir(exist_ok=True)
    require(OUT.resolve(strict=True) == OUT, "OUT")
    started = time.monotonic()
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        work = Path(tmp).resolve()
        require(work.parent == OUT, "WORK")
        env = lab.env_for(work)
        schema = "relay" + secrets.token_hex(6)
        with lab.database(work, "legacy", env) as (original, _, first), \
                lab.database(work, "relay", env) as (relay, port, second), \
                lab.database(work, "new", env) as (new, _, third):
            def init(cli, ini):
                ident = lab.run(cli, work, env, b"SELECT @@server_uuid;").decode().strip()
                lab.run(cli, work, env, f"CREATE DATABASE {schema} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;".encode())
                return shadow.Endpoint(ini, ident)
            a,b,c = init(original,first),init(relay,second),init(new,third)
            require(len({a.server_uuid,b.server_uuid,c.server_uuid}) == 3, "UUID")
            lab.run(original+[schema], work, env, ddl)
            lab.run(original+[schema], work, env, seed + b"""
                INSERT INTO site_settings(setting_key,setting_value)
                    VALUES ('listening.catalog.v1','{"revision":1,"trackIds":[1]}');
                INSERT INTO tags(name,type) VALUES (CONVERT(X'EC9585EAB8B00A09275C' USING utf8mb4),'INSTRUMENT');
                ALTER TABLE users AUTO_INCREMENT=800;
                ALTER TABLE questions AUTO_INCREMENT=555;
                ALTER TABLE tracks AUTO_INCREMENT=1201;
            """)
            def job(source, target):
                return shadow.Copy(source, target, schema, lab.MYSQL/"mysql.exe", lab.MYSQL/"mysqldump.exe",
                                   work, lambda: True)
            start = time.monotonic()
            raw = job(a,b)
            def readonly(q):
                # Only calls from the pinned schema guard and fixed projection above.
                require(all(part.lstrip().startswith(("SELECT ", "SHOW ")) for part in q.split(";")
                            if part.strip()), "READ")
                return raw._query(a, "START TRANSACTION READ ONLY;\n"+q+"\nROLLBACK;")
            initial = capture(readonly)
            rows = extract(readonly, initial, ddl)
            require(raw.target_read("SHOW TABLES;") == "", "EMPTY")
            raw._query(b, ddl)
            require(guard.tables(raw.target_read, False) == initial.baseline.tables, "SHAPE")
            raw._query(b, "START TRANSACTION;\n"+rows+"\nCOMMIT;")
            del rows
            restore_counters(raw, initial)
            copied = time.monotonic()
            print("RELAY 43 520", initial.baseline.rows, "ROWS 38 NEXT", round(copied-start,2), flush=True)

            def reader(name, scope):
                key = secrets.token_hex(24)
                lab.run(relay, work, env, (f"CREATE USER '{name}'@'127.0.0.1' IDENTIFIED BY '{key}';"
                    f"GRANT SELECT ON `{schema}`.{scope} TO '{name}'@'127.0.0.1';").encode())
                cnf = work / (name+".cnf")
                with cnf.open("x", encoding="ascii") as f:
                    f.write(f"[client]\nprotocol=tcp\nhost=127.0.0.1\nport={port}\nuser={name}\npassword={key}\n")
                return shadow.Endpoint(cnf,b.server_uuid)

            limited = job(reader("insufficient","tracks"), c)
            refused("SCHEMA_SET", limited.capture)
            user = reader("snapshotreader","*")
            candidate = job(user,c)
            grants = candidate.source_read("SHOW GRANTS;").splitlines()
            require(len(grants) == 2 and grants[0].startswith("GRANT USAGE ON *.* TO ")
                    and grants[1].startswith(f"GRANT SELECT ON `{schema}`.* TO ")
                    and all("GRANT OPTION" not in item for item in grants), "READER_SCOPE")
            require(candidate.source_read("SELECT CURRENT_ROLE();") == "NONE", "ROLES")
            for owner in (readonly, candidate.target_read):
                require(owner("SELECT COUNT(*) FROM mysql.user WHERE User IN ('insufficient','snapshotreader');")
                        == "0", "USER_ISOLATION")
            wrong = job(replace(user,server_uuid=str(uuid.uuid4())),c)
            refused("CLIENT_OR_SIZE", wrong.source_read, "SHOW TABLES;")
            require(candidate.capture() == initial == capture(raw.target_read), "READER_DRIFT")
            # Mismatching baseline simulates a capture superseded before use, without writing to legacy.
            drift = replace(initial, next_ids=initial.next_ids[:-1])
            refused("SOURCE_DRIFT", candidate.verify, drift, guard.HEADER)
            require(capture(readonly) == initial, "LEGACY_DRIFT")
            validated = time.monotonic()
            candidate.migrate_once(initial, MIGRATIONS, guard.HEADER, ddl)
            migrated = time.monotonic()
            candidate.verify(initial, guard.HEADER)
            require(initial == capture(readonly) == capture(raw.target_read), "LEGACY_OR_RELAY_DRIFT")
            print("PASS 52 ALL_ROWS NEXT_38 NO_ACCOUNT_COPY READER_ONLY OWNER_VERIFIED", flush=True)
            print("SECONDS setup relay controls migration final", *(round(y-x,2) for x,y in zip(
                [started,start,copied,validated,migrated], [start,copied,validated,migrated,time.monotonic()])), flush=True)
    require(not work.exists(), "CLEANUP")
    print("PASS CLEANUP WALL_SECONDS",round(time.monotonic()-started,2), flush=True)


if __name__ == "__main__":
    test()
