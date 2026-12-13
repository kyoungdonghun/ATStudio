"""WI057 synthetic test. Ephemeral loopback-only roles, no arguments or operator inputs."""
from dataclasses import replace
import os
from pathlib import Path
import runpy
import secrets
import sys
import tempfile
import time
import uuid

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "build/WI-20261213-ATS-057"
sys.path.insert(0, str(HERE))
import guard
import shadow
from relay import Relay, _relay_rows
from test_replay import LAB, SEED, MIGRATIONS, pin, refused
from guard import require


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
        schema = "ats_test" + secrets.token_hex(4)
        with lab.database(work, "legacy", env) as (legacy, _, first), \
                lab.database(work, "relaydb", env) as (relay, port, second), \
                lab.database(work, "new", env) as (new, _, third):
            def init(cli, ini):
                ident = lab.run(cli, work, env, b"SELECT @@server_uuid;").decode().strip()
                lab.run(cli, work, env, f"CREATE DATABASE {schema} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;".encode())
                return shadow.Endpoint(ini, ident)
            origin,owner,dest = init(legacy,first),init(relay,second),init(new,third)
            lab.run(legacy+[schema], work, env, ddl)
            lab.run(legacy+[schema], work, env, seed + b"""
                INSERT INTO site_settings(setting_key,setting_value)
                    VALUES ('listening.catalog.v1','{"revision":1,"trackIds":[1]}');
                ALTER TABLE users AUTO_INCREMENT=800;
                ALTER TABLE tracks AUTO_INCREMENT=1201;
            """)
            # Distinct synthetic bodies include Hangul and a quote, newline, tab and backslash.
            prefix = "음원 시험".encode().hex()
            rows = ",".join(f"('proof-{n}',CONCAT(REPEAT('x',256),CONVERT(X'{prefix}270A095C' USING utf8mb4)))"
                            for n in range(2874))
            lab.run(legacy+[schema], work, env, ("INSERT INTO site_settings(setting_key,setting_value) VALUES "
                                                + rows + ";").encode())
            def reader(name, scope):
                key = secrets.token_hex(24)
                lab.run(relay, work, env, (f"CREATE USER '{name}'@'127.0.0.1' IDENTIFIED BY '{key}';"
                    f"GRANT SELECT ON `{scope}`.* TO '{name}'@'127.0.0.1';").encode())
                cnf = work / (name+".cnf")
                with cnf.open("x", encoding="ascii") as f:
                    f.write(f"[client]\nprotocol=tcp\nhost=127.0.0.1\nport={port}\nuser={name}\npassword={key}\n")
                return shadow.Endpoint(cnf,owner.server_uuid)
            pattern = reader("broad",schema)
            scoped = reader("specific",schema.replace("_", "\\_"))
            permitted, fenced = True, True
            def build(label, who=scoped, limit=4*1024**2, b1=origin, fence=lambda: fenced):
                home = work/label
                (home / "relay").mkdir(parents=True)
                (home / "destination").mkdir()
                return Relay(b1, owner, who, dest, schema, lab.MYSQL/"mysql.exe",lab.MYSQL/"mysqldump.exe",
                        home, lambda: permitted, fence, limit)
            start = time.monotonic()
            migration = build("positive")
            baseline = migration.capture()
            require(baseline.baseline.rows == 2941, "SCALE")
            print("CAPTURE 43 520 2941 NEXT_38", flush=True)
            fenced = False
            refused("FENCE", migration.capture)
            fenced = True
            permitted = False
            refused("AUTHORITY", migration.capture)
            permitted = True
            refused("CLIENT_UNCERTAIN", build("bad", b1=replace(origin,server_uuid=str(uuid.uuid4()))).capture)
            refused("PROJECTION", _relay_rows, "", {}, baseline.baseline, 1024**2)
            refused("INPUT_LIMIT", _relay_rows, "users\t41424344", {"users":["nickname"]}, baseline.baseline, 31)
            broad = build("broadclaim",pattern)
            refused("READER_SCOPE", broad._reader)
            pattern.defaults.touch()
            refused("INPUT_DRIFT", broad.capture)
            injected = build("override")
            (work/"override/relay/unused-login-path").touch()
            refused("LOGIN_OVERRIDE", injected.capture)
            claim = work/"lost/relay/b2-shadow.claim"
            lost = build("lost",fence=lambda: not claim.exists())
            refused("FENCE", lost.migrate_once, baseline, ddl, MIGRATIONS, guard.HEADER)
            require(claim.exists(), "CLAIM_REMOVED")
            migration._reader()
            print("EXACT_GRANT", flush=True)
            small = build("smaller",limit=1024**2)
            refused("OUTPUT_LIMIT", small.migrate_once, baseline, ddl, MIGRATIONS, guard.HEADER)
            refused("CLAIM", small.migrate_once, baseline, ddl, MIGRATIONS, guard.HEADER)
            require(small._a.target_read("SHOW TABLES;")==small._b.target_read("SHOW TABLES;")=="","PARTIAL")
            invalid = build("mismatch")
            refused("ORIGINAL_DRIFT", invalid.migrate_once, replace(baseline,settings=baseline.settings+"!"),
                    ddl, MIGRATIONS, guard.HEADER)
            verified = time.monotonic()
            print("EMPTY_AFTER_LIMIT",flush=True)
            size, raised = migration.migrate_once(baseline, ddl, MIGRATIONS, guard.HEADER)
            require(raised == 2, "COUNTERS")
            q = migration._b.target_read
            require(q("SELECT COUNT(*) FROM users WHERE phone_company IS NULL;") == "32", "NULLS")
            require(q("SELECT COUNT(*) FROM site_settings WHERE RIGHT(HEX(setting_value),"
                      f"{len(prefix)+8})='{prefix.upper()}270A095C';") == "2874", "UTF8")
            refused("CLAIM", migration.migrate_once, baseline, ddl, MIGRATIONS, guard.HEADER)
            print("PASS 43 43 52 NEXT_38 CORRECTIONS", raised,"RELAY_BYTES", size, flush=True)
            print("SECONDS setup negatives_and_capture migration",round(start-started,2),
                  round(verified-start,2),round(time.monotonic()-verified,2), flush=True)
    require(not work.exists(), "CLEANUP")
    print("PASS CLEANUP WALL_SECONDS",round(time.monotonic()-started,2),flush=True)


if __name__ == "__main__":
    test()
