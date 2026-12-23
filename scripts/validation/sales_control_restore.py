"""WI111 / WI004. Windows synthetic drill only. No operator inputs or existing backups."""
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS / "deployment/backup"))
from sales_migration import project as p, rehearse as r
from validation.sales_roundtrip import table_definitions

RELEASE18 = "ats-local-18-20261220"
SCHEMAS = (p.TARGET, p.CONTROL)


def marker(sql):
    sql(f"""USE {p.TARGET};
        START TRANSACTION;
        INSERT INTO users(id,nickname,email,password,is_verified,role)
          VALUES(2,'fixture','storage@example.invalid','disabled',1,'USER');
        INSERT INTO payment_orders(order_id,user_id,purpose,provider,status,subscription_id,
                                   billing_cycle,amount,expires_at)
          SELECT 'wi111',2,'SUBSCRIBE','TOSS','PENDING_PROVIDER_CONFIRMATION',id,
                 'MONTHLY',price_monthly,NOW()+INTERVAL 1 DAY FROM subscriptions
          WHERE name='STANDARD' AND user_type='INDIVIDUAL';
        COMMIT;
        ALTER TABLE payment_orders AUTO_INCREMENT=7111;""")


def definitions(sql, db, names):
    # Use the shared parser on SHOW CREATE TABLE only. Quoted defaults,
    # comments and the actual generator option must all remain exact.
    columns = sql(f"""SELECT table_name,column_name,character_set_name,collation_name
        FROM information_schema.columns WHERE table_schema='{db}'
        ORDER BY table_name,ordinal_position""")

    structure = table_definitions(lambda statement: sql(f"USE {db}; {statement}"), sorted(names))
    return structure, columns


def snapshot(sql, root, launch, original_id):
    # Recovery checks the original evidence. Admission separately checks the
    # identity of the running MySQL server, which must differ after recovery.
    p.need(sql(f"SELECT id,release_id,digest,server_uuid FROM {p.CONTROL}.launch")
           == f"1\t{p.RELEASE}\t{launch}\t{original_id}" and
           all(p.matches(root/name, launch) for name in ("reserved", "receipt")),
           "original proof mismatch")
    p.only_tables(sql)
    state = []
    for db, count in [(p.TARGET, 62), (p.CONTROL, 1)]:
        names = p.inventory(sql, db)
        p.need(len(names) == count, "inventory")
        state.append((names, definitions(sql, db, names), p.contents(sql, db, names),
                      p.generators(sql, db)))
    p.need("payment_orders\t7111" in state[0][-1].splitlines(), "high water")
    p.need(sql(f"""USE {p.TARGET};
        SELECT user_id,status,amount FROM payment_orders WHERE order_id='wi111'""")
        == "2\tPENDING_PROVIDER_CONFIRMATION\t9900.00", "marker")
    return state, p.manifest(sql, root, p.TARGET)


def dump(sql, root, port, bundle):
    # Only this local instance has the temporary read-only identity.
    key = secrets.token_hex(24)
    sql(f"""CREATE USER 'drill'@'127.0.0.1' IDENTIFIED BY '{key}';
        GRANT SELECT ON {p.TARGET}.* TO 'drill'@'127.0.0.1';
        GRANT SELECT ON {p.CONTROL}.* TO 'drill'@'127.0.0.1';""")
    env = dict(MYSQL_TEST_LOGIN_FILE=str(root/"empty.cnf"), MYSQL_PWD=key,
               **{k: os.environ[k] for k in ("SystemRoot", "TEMP", "TMP")})
    # There are no other writers throughout either dump or the disk copy.
    for db in SCHEMAS:
        args = [str(r.MYSQL/"mysqldump.exe"), "--no-defaults", "--protocol=TCP",
                "-h127.0.0.1", "-P"+port, "-udrill", "--no-tablespaces",
                "--single-transaction", "--skip-triggers", "--skip-add-drop-table",
                "--skip-add-locks", "--hex-blob", "--set-gtid-purged=OFF", db]
        with (bundle/(db+".sql")).open("xb") as out:
            subprocess.run(args, env=env, stdout=out, check=True, timeout=30)
    for name in ("reserved", "receipt"):
        shutil.copyfile(root/name, bundle/name)
    for name in ("public", "private"):
        shutil.copytree(root/name, bundle/name)


def disk(folder):
    return {path.relative_to(folder): p.file_hash(path)
            for path in folder.rglob("*") if path.is_file()}


def reject(check, reason):
    try:
        check()
    except ValueError as error:
        if str(error) == reason:
            return
        raise
    raise AssertionError(reason)


def probe_proof(sql, root, launch):
    # Use the identity-matched server so UUID rejection cannot mask a bad proof.
    p.verify_launch(sql, root, launch)
    wrong = ("1" if launch[0] == "0" else "0") + launch[1:]
    reject(lambda: p.verify_launch(sql, root, wrong), "receipt disagreement")
    for name, other in (("reserved", "receipt"), ("receipt", "reserved")):
        partial = root/("only-"+name)
        partial.mkdir()
        shutil.copyfile(root/name, partial/name)
        reject(lambda: p.verify_launch(sql, partial, launch), "receipt disagreement")
        p.write_once(partial/other, wrong)
        reject(lambda: p.verify_launch(sql, partial, launch), "receipt disagreement")
    with patch.object(p, "RELEASE", "wrong-local-release"):
        reject(lambda: p.verify_launch(sql, root, launch), "receipt disagreement")


def restore(sql, target, original_id, launch, expected, pinned):
    recovered_id = sql("SELECT @@server_uuid")
    p.need(original_id and recovered_id and original_id != recovered_id, "instance isolation")
    p.need(disk(target) == pinned, "damaged copy")
    for db in SCHEMAS:
        sql(f"CREATE DATABASE {db}")
        p.need(not p.inventory(sql, db), "nonempty restore")
        sql(f"USE {db};\n" + (target/(db+".sql")).read_text(encoding="utf8"))
    p.need(snapshot(sql, target, launch, original_id) == expected, "restore mismatch")
    reject(lambda: p.verify_launch(sql, target, launch), "receipt disagreement")
    p.need(sql("SELECT @@server_uuid") == recovered_id and disk(target) == pinned and
           snapshot(sql, target, launch, original_id) == expected, "recovery changed")


def run():
    with r.isolated() as (sql, root, port), patch.object(p, "RELEASE", RELEASE18):
        proof = r.setup(sql, root, "disabled")
        launch = p.transfer(sql, root, proof)
        marker(sql)
        original_id = proof["instance"]
        probe_proof(sql, root, launch)
        expected = snapshot(sql, root, launch, original_id)
        p.need(len(expected[1]) == 4 and expected[1] == proof["files"], "projected media")
        bundle = root/"capture"
        bundle.mkdir()
        dump(sql, root, port, bundle)
        p.need(snapshot(sql, root, launch, original_id) == expected, "capture drift")
        pinned = disk(bundle)
        inputs = {Path(name) for name in ("reserved", "receipt", *proof["files"])}
        inputs.update(Path(db+".sql") for db in SCHEMAS)
        p.need(set(pinned) == inputs, "incomplete capture")
        target = root/"restore"
        shutil.copytree(bundle, target)

        def validate():
            p.need(disk(target) == pinned, "damaged copy")

        for path in pinned:
            file = target/path
            with file.open("ab") as stream:
                stream.write(b"!")
            reject(validate, "damaged copy")
            shutil.copyfile(bundle/path, file)
        validate()
        with r.isolated() as (recovery_sql, recovery_root, recovery_port):
            p.need(port != recovery_port and root != recovery_root, "shared restore endpoint")
            recovery = recovery_root/"restore"
            shutil.copytree(target, recovery)
            restore(recovery_sql, recovery, original_id, launch, expected, pinned)
        p.verify_launch(sql, root, launch)
        p.need(snapshot(sql, root, launch, original_id) == expected and disk(bundle) == pinned and
               p.contents(sql, p.SOURCE, p.inventory(sql, p.SOURCE)) == proof["source"] and
               p.generators(sql, p.SOURCE) == proof["generators"] and
               p.manifest(sql, root/"source") == proof["files"], "capture changed")
        print("PASS", RELEASE18, "second instance, 62+1 tables/rows/generators, files", len(expected[1]),
              "damage rejects", len(pinned), "missing or mismatched proof, release and UUID rejected",
              "source unchanged")
    print("CLEAN")


if __name__ == "__main__":
    run()
