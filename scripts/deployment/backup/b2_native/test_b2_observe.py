"""Offline synthetic probes. No live unit, service, repository, SQL connection or credentials."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import b2_observe as obs
from backup_protocol import GateError, encoded, digest

HEADER = b"ATSTUDIO-B2-EXCLUSIONS-V1\n"
EMPTY = "0"*64
TRIAL = "00000000-1111-4000-b123-0123456789ab"
IDS = [digest(encoded(i)) for i in range(22)]
ROOT = HERE.parents[3]


def chain(*events):
    raw, head = HEADER, EMPTY
    for event in events:
        head = digest((head+":"+event).encode())
        raw += f"{event} {head}\n".encode()
    return raw, head


class Admission(unittest.TestCase):
    def test_tables(self):
        raw = (ROOT / "src/main/resources/schema.sql").read_bytes()
        self.assertEqual(obs.SCHEMA_SHA, digest(raw))
        names = sorted(re.findall(r"^CREATE TABLE (\w+)", raw.decode(), re.M))
        self.assertEqual(len(names), 52)
        rows = [t+"\tBASE TABLE\tInnoDB" for t in names]
        obs.verify_tables(names, rows)
        for fields, actual in [(names[:-1], rows[:-1]), (names, rows + rows[-1:]),
                               (names, [rows[0].replace("InnoDB","MyISAM"), *rows[1:]])]:
            with self.assertRaises(GateError):
                obs.verify_tables(fields, actual)

    def test_release(self):
        candidate = ROOT / "build/WI-20261212-ATS-020/candidate"
        if not candidate.exists():
            self.skipTest("WI020 ignored artifact absent")
        jar, = (candidate/"backend").glob("*.jar")
        config = dict(release_root=str(candidate))
        with patch.multiple(obs, RELEASE=candidate, JAR=jar), patch.object(obs.runtime,"checked_path",side_effect=lambda p,**kw:p):
            self.assertTrue(obs.verify_release(config))
            with patch.object(obs,"FRONTEND_SHA",EMPTY), self.assertRaisesRegex(GateError,"B2_FRONTEND"):
                obs.verify_release(config)

    def test_mode(self):
        args = ["java","-jar","app.jar"] + ["--"+k+"="+str(v).lower() for k,v in obs.B2_MODE.items()]
        self.assertEqual(obs.mode_properties(args)["app.listening.enabled"],"false")
        for bad in [args[:-1], args+[args[-1]], args+["--app.listening.pilotEnabled=true"],
                    args[:3]+["--app.listening.enabled=true"]+args[4:]]:
            with self.assertRaises(GateError):
                obs.mode_properties(bad)

    def test_14_to_21(self):
        pinned = dict(original_snapshots=IDS[:14], prior_snapshot_id=IDS[13])
        for n in range(14,22):
            baseline = dict(**pinned,completed_snapshots=IDS[14:n])
            self.assertEqual(obs.inventory(pinned,baseline,IDS[:n][::-1]), IDS[n-1])
            for current in [IDS[:n+1], IDS[:n-1], IDS[1:n+1], IDS[:n-1]+[IDS[0]]]:
                with self.assertRaises(GateError):
                    obs.inventory(pinned,baseline,current)
        with self.assertRaises(GateError):
            obs.inventory(pinned,dict(**pinned,completed_snapshots=IDS[14:]),IDS)

    def test_preflight_dump_memory_only(self):
        config = dict(online=dict(mysqldump_binary="/fixture", schema="trial"),
                      mysql_defaults_file="/unused", limits=dict(dump_bytes=64*2**20))
        good = "".join("CREATE TABLE `"+name+"` (id BIGINT);" for name in obs.B2_TABLES).encode()
        good += f"INSERT INTO `b2_trial_control` VALUES (1,NULL,'{EMPTY}');".encode()
        with patch.object(obs,"read_ledger",return_value=HEADER), \
             patch.object(obs.runtime,"LinuxMonitor"), patch.object(obs.runtime,"LinuxRunner") as runner:
            run = runner.return_value.run
            run.return_value = Mock(data=good,code=0)
            obs.preflight_dump(config)
            args,cap = run.call_args.args
            self.assertEqual(cap,16*2**20)
            self.assertIn("--single-transaction",args)
            self.assertFalse(run.call_args.kwargs)
            for bad in [good+b"DELIMITER $$;", b"a"*(cap+1), b"("*1000001, good.split(b";",1)[1],
                        good.replace(EMPTY.encode(),IDS[0].encode()),
                        good+b"INSERT INTO `b2_trial_file_cleanup` VALUES ('PRIVATE','synthetic');"]:
                run.return_value = Mock(data=bad,code=0)
                with self.assertRaises(GateError):
                    obs.preflight_dump(config)

    def test_ledger(self):
        pilot = "PILOT:"+IDS[0]
        raw, head = chain(pilot,IDS[1],IDS[2])
        self.assertEqual(obs.ledger_head(raw), (head,set(IDS[1:3])))
        self.assertEqual(obs.ledger_head(HEADER), (EMPTY,set()))
        for bad in [b"", raw[:-1], raw.replace(IDS[0].encode(),IDS[4].encode()),
                    chain("CLOSE")[0],chain(IDS[1],IDS[1])[0],chain(IDS[1],pilot)[0]]:
            with self.assertRaises(GateError):
                obs.ledger_head(bad)

    def test_erasure(self):
        raw, head = chain(IDS[0])
        config = dict(online=dict(schema="trial"))
        ok = f"1\t{head}\t1\t0\t0"
        with patch.object(obs,"read_ledger",return_value=raw) as read, \
             patch.object(obs,"witness",return_value=IDS[3]), patch.object(obs,"command") as command:
            command.return_value = (ok+"\n"+IDS[1]+"\n").encode()
            config["online"]["mysql_binary"] = "/fixture"
            config["mysql_defaults_file"] = "/unused"
            self.assertEqual(obs.verify_erasure(config),IDS[3])
            self.assertIn("START TRANSACTION READ ONLY", command.call_args.args[1][-1])
            for bad in [ok[:-1]+"1", ok[:-3]+"1\t0", ok[:-5]+"0\t0\t0", ok.replace(head,EMPTY),
                        ok+"\n"+IDS[0],ok+"\n"+ok,""]:
                command.return_value = bad.encode()
                with self.assertRaises(GateError):
                    obs.verify_erasure(config)
            read.side_effect = [raw,HEADER]
            command.return_value = ok.encode()
            with self.assertRaisesRegex(GateError,"B2_LEDGER_DRIFT"):
                obs.verify_erasure(config)

    def test_independent_archive(self):
        import b2_witness as signer
        openssl = Path(shutil.which("openssl") or r"C:\Program Files\Git\usr\bin\openssl.exe")
        if not openssl.is_file():
            self.skipTest("No local OpenSSL")
        with tempfile.TemporaryDirectory() as tmp:
            host = Path(tmp)
            independent = host/"independent"
            independent.mkdir()
            archive = independent/"archive"
            archive.mkdir()
            (independent/"out").mkdir()
            (host/"witnesses").mkdir()
            machine = independent/"fixture-machine"
            machine.write_bytes(b"second")
            (archive/"initial.ledger").write_bytes(HEADER)
            ledger = independent/"latest.ledger"
            raw, head = chain(IDS[0])
            ledger.write_bytes(raw)
            key = independent/"ed25519.key"
            pub = independent/"witness.pem"
            subprocess.run([openssl,"genpkey","-algorithm","ED25519","-out",key],
                           capture_output=True,timeout=10,check=True)
            subprocess.run([openssl,"pkey","-in",key,"-pubout","-out",pub],
                           capture_output=True,timeout=10,check=True)
            shutil.copyfile(pub,host/"witness.pem")
            auth = dict(approval_ref="fixture", witness_public_key_sha256=obs.sha(pub),
                        openssl_sha256=obs.sha(openssl))
            policy = dict(approval_ref="fixture", first_day="2026-12-13", repository_id=IDS[2],
                          machine_sha256=IDS[1], initial_sha256=digest(HEADER),
                          signer_openssl_sha256=obs.sha(openssl), witness_public_key_sha256=obs.sha(pub))
            (independent/"policy.json").write_bytes(encoded(policy))
            config = dict(b2_authority=auth, repository_id=IDS[2], online=dict(machine_sha256=IDS[1]))
            now = obs.protocol.timestamp("2026-12-13T02:55:00+09:00")
            with patch.multiple(signer, ROOT=independent, OPENSSL=openssl, MACHINE=machine), \
                 patch.multiple(obs, BASE=host, COMMISSION=host, OPENSSL=openssl), \
                 patch.object(signer,"checked_path",side_effect=lambda p,**kw:p), \
                 patch.object(obs.runtime,"checked_path",side_effect=lambda p,**kw:p), \
                 patch.object(obs.time,"time",return_value=now) as clock:
                signer.issue()
                for file in (independent/"out").iterdir():
                    shutil.copyfile(file,host/"witnesses"/file.name)
                self.assertEqual(len(obs.witness(config,raw,head)),64)
                self.assertEqual((archive/"2026-12-13.ledger").read_bytes(),raw)
                with self.assertRaises(FileExistsError):
                    signer.issue()
                clock.return_value = now+86400
                ledger.write_bytes(HEADER)
                with self.assertRaisesRegex(GateError,"WITNESS_HISTORY"):
                    signer.issue()
                ledger.write_bytes(chain(IDS[0],IDS[2])[0])
                signer.issue()
                clock.return_value += 86400
                (archive/"initial.ledger").write_bytes(raw)
                with self.assertRaisesRegex(GateError,"WITNESS_INITIAL"):
                    signer.issue()
                (archive/"initial.ledger").write_bytes(HEADER)
                (archive/"2026-12-13.ledger").write_bytes(HEADER)
                with self.assertRaisesRegex(GateError,"WITNESS_PRIOR"):
                    signer.issue()
                (archive/"2026-12-13.ledger").write_bytes(raw)
                for i in range(5):
                    signer.issue()
                    clock.return_value += 86400
                self.assertEqual(len(list((independent/"out").glob("*.sig"))), 7)
                with self.assertRaisesRegex(GateError,"WITNESS_WINDOW"):
                    signer.issue()
        self.assertFalse(host.exists())

    def test_detached_witness(self):
        openssl = Path(shutil.which("openssl") or r"C:\Program Files\Git\usr\bin\openssl.exe")
        if not openssl.is_file():
            self.skipTest("No local OpenSSL")
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base/"witnesses").mkdir()
            key = base/"fixture.key"
            pub = base/"witness.pem"
            day = "2026-12-13"
            now = obs.protocol.timestamp(day+"T03:00:00+09:00")
            path = base/"witnesses"/(day+".json")
            sig = path.with_suffix(".json.sig")
            def local(*argv):
                subprocess.run([str(openssl), *argv],capture_output=True,timeout=10,check=True)
            local("genpkey","-algorithm","ED25519","-out",key)
            local("pkey","-in",key,"-pubout","-out",pub)
            auth = dict(approval_ref="fixture", witness_public_key_sha256=obs.sha(pub), openssl_sha256=obs.sha(openssl))
            config = dict(b2_authority=auth, repository_id=IDS[0], online=dict(machine_sha256=IDS[1]))
            issued = now-300
            data = encoded(dict(version=1,day=day,issued_at=obs.stamp(issued),approval_ref="fixture",
                                repository_id=IDS[0],machine_sha256=IDS[1],ledger_sha256=digest(HEADER),erasure_head=EMPTY))
            path.write_bytes(data)
            local("pkeyutl","-sign","-inkey",key,"-rawin","-in",path,"-out",sig)
            with patch.multiple(obs, BASE=base, COMMISSION=base, OPENSSL=openssl), \
                 patch.object(obs.runtime,"checked_path",side_effect=lambda p,**kw:p), \
                 patch.object(obs.time,"time",return_value=now) as clock:
                self.assertEqual(obs.witness(config,HEADER,EMPTY),digest(data))
                for offset in [-1,2401]:
                    clock.return_value = issued+offset
                    with self.assertRaises(GateError):
                        obs.witness(config,HEADER,EMPTY)
                clock.return_value = now
                with self.assertRaises(GateError):
                    obs.witness(config,*chain(IDS[2]))
                sig.write_bytes(bytes(64))
                with self.assertRaisesRegex(GateError,"DAILY_COMMAND"):
                    obs.witness(config,HEADER,EMPTY)
                path.write_bytes(data.replace(obs.stamp(issued).encode(),obs.stamp(now).encode()))
                local("pkeyutl","-sign","-inkey",key,"-rawin","-in",path,"-out",sig)
                with self.assertRaisesRegex(GateError,"B2_WITNESS_WINDOW"):
                    obs.witness(config,HEADER,EMPTY)
        self.assertFalse(base.exists())

def synthetic_database():
    """Opt-in local Windows rehearsal. Never use any installed client defaults."""
    sys.path.insert(0, str(ROOT/"scripts/validation/synthetic-full-restore"))
    import windows_roundtrip as lab

    schema = (ROOT/"src/main/resources/schema.sql").read_bytes()
    obs.require(digest(schema) == obs.SCHEMA_SHA, "FIXTURE_SCHEMA")
    folder = ROOT/"build/WI-20261212-ATS-029"
    folder.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="fixture-",dir=folder) as tmp:
        work = Path(tmp)
        env = lab.env_for(work)
        with lab.database(work,"isolated",env) as (client, _, ini):
            schema_name = lab.SCHEMA
            lab.run(client,work,env,f"CREATE DATABASE {schema_name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;".encode())
            lab.run([*client,schema_name],work,env,schema)
            config = dict(online=dict(schema=schema_name,mysql_binary=str(lab.MYSQL/"mysql.exe"),
                                      mysqldump_binary=str(lab.MYSQL/"mysqldump.exe")),
                          mysql_defaults_file=str(ini),limits=dict(dump_bytes=16*2**20))
            def isolated(args):
                obs.require(args[1] == "--defaults-extra-file="+str(ini), "DEFAULTS_PATH")
                return lab.run([args[0],"--defaults-file="+str(ini),*args[2:]],work,env,timeout=25)

            def dump(args,cap):
                data = isolated(args)
                obs.require(0 < len(data) <= cap, "DUMP_LIMIT")
                print("WI020_DUMP_BYTES",len(data))
                return Mock(data=data,code=0)

            with patch.object(obs,"command",side_effect=lambda c,args,cap: isolated(args)), \
                 patch.object(obs,"read_ledger",return_value=HEADER) as ledger, \
                 patch.object(obs,"witness",return_value=IDS[1]), patch.object(obs.runtime,"LinuxMonitor"), \
                 patch.object(obs.runtime,"LinuxRunner") as runner:
                runner.return_value.run.side_effect = dump
                query = obs.database_reader(config)
                rows = query("SELECT TABLE_NAME,TABLE_TYPE,COALESCE(ENGINE,'') FROM information_schema.TABLES "
                             f"WHERE TABLE_SCHEMA='{schema_name}' ORDER BY TABLE_NAME").splitlines()
                obs.verify_tables(obs.B2_TABLES,rows)
                obs.require(obs.verify_erasure(config) == IDS[1],"EMPTY_QUEUE")
                obs.preflight_dump(config)
                def change(sql):
                    lab.run([*client,schema_name],work,env,sql.encode())
                def reject(check, code):
                    with unittest.TestCase().assertRaisesRegex(GateError,code):
                        check(config)
                change("INSERT INTO users(id,nickname,email) VALUES (1,'synthetic','trial@example.invalid');"
                       f"INSERT INTO b2_trial_members(user_id,trial_key,source) VALUES (1,'{TRIAL.upper()}','SIGNUP');"
                       "INSERT INTO storage_mutations(operation_id,domain,mutation_type,storage_root,new_key,state)"
                       f" VALUES ('{TRIAL}','TRACK','CREATE','PUBLIC','synthetic','DONE');")
                obs.check_media_idle(query, schema_name)
                obs.verify_erasure(config)
                obs.preflight_dump(config)
                change("UPDATE storage_mutations SET state='FAILED';")
                with unittest.TestCase().assertRaisesRegex(GateError,"DAILY_MEDIA_BUSY"):
                    obs.check_media_idle(query, schema_name)
                reject(obs.preflight_dump,"B2_DUMP_MUTATION_PENDING")
                change("UPDATE storage_mutations SET state='DONE';"
                       "UPDATE b2_trial_members SET trial_key='invalid';")
                reject(obs.verify_erasure,"B2_ERASURE_OR_PENDING")
                reject(obs.preflight_dump,"B2_DUMP_MEMBER")
                change(f"UPDATE b2_trial_members SET trial_key='{TRIAL}', closing_at=NOW();")
                reject(obs.verify_erasure,"B2_ERASURE_OR_PENDING")
                reject(obs.preflight_dump,"B2_DUMP_MEMBER")
                change("UPDATE b2_trial_members SET closing_at=NULL;"
                       "INSERT INTO b2_trial_file_cleanup VALUES ('PRIVATE','synthetic');")
                reject(obs.verify_erasure,"B2_ERASURE_OR_PENDING")
                reject(obs.preflight_dump,"B2_DUMP_ERASURE_OR_PENDING")
                ledger.return_value, head = chain(digest(("trial-key:"+TRIAL).encode()))
                change("DELETE FROM b2_trial_file_cleanup WHERE file_key='synthetic';"
                       f"UPDATE b2_trial_control SET erasure_head='{head}';")
                reject(obs.verify_erasure,"B2_ERASURE_OR_PENDING")
                reject(obs.preflight_dump,"B2_DUMP_EXCLUDED")
                print("TABLES_52_EMPTY_AND_POPULATED_VALID_MUTATION_UUID_CLOSING_PENDING_EXCLUDED_REJECTED")
    obs.require(not work.exists(),"FIXTURE_CLEANUP")
    print("FIXTURE_CLEANUP_OK")


if __name__ == "__main__" and sys.argv[1:] == ["--synthetic-mysql"]:
    synthetic_database()

