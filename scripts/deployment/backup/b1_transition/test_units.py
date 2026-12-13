"""Synthetic unit contract tests. No systemd, DNS, process launch or native calls."""
from dataclasses import replace
import hashlib
from pathlib import Path
import sys
import unittest
import json
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import unit_plan as plan
import adapter
import entry


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Units(unittest.TestCase):
    def setUp(self):
        for api in ("socket.socket", "socket.getaddrinfo", "subprocess.Popen"):
            self.enterContext(patch(api, side_effect=AssertionError("external operation")))
        self.source = plan.Source(110, 220, plan.APPROVED_ROOT+"/state_dir",
                                  plan.APPROVED_ROOT+"/mailbox", plan.LOCK, ("127.0.0.53",),
                                  ("192.0.2.20", "192.0.2.19"), ("/etc/fixture/x","/etc/fixture/y","/etc/fixture/z"))
        self.pins = plan.Binding(sha(b"test-interpreter"), sha(b"test-dependencies"),
                                 sha((HERE/"adapter.py").read_bytes()), sha((HERE/"entry.py").read_bytes()))
        self.units = plan.render(self.source, self.pins)
        self.hashes = {key:sha(value) for key,value in self.units.items()}
        self.worker, self.cache = (self.units[name].decode() for name in (adapter.WORKER,adapter.CACHE))

    def reject(self, field, values):
        for value in values:
            with self.subTest(field=field,value=value), self.assertRaises(ValueError):
                plan.render(replace(self.source, **{field:value}), self.pins)

    def test_archived_contract(self):
        archive = HERE.parents[3]/"build/WI-20261212-ATS-045/b1-final.zip"
        data = adapter.members(adapter.regular(archive,adapter.SIZE))
        self.assertIn(adapter.WORKER.encode(), data["final_scope.py"])
        self.assertIn(adapter.CACHE.encode(), data["final_job.py"])
        for part in (b"atstudio-b1-final-cache", b"atstudio-b1-final-worker", b"cache-reclaim"):
            self.assertIn(part,data["daily_watch.py"])
            self.assertIn(part.decode(),self.worker + self.cache)
        self.assertIn("MemoryHigh=768M", self.worker)
        self.assertIn("RuntimeMaxSec=1800", self.worker)
        self.assertIn("SystemCallFilter=~ptrace process_vm_readv process_vm_writev", self.worker)
        self.assertNotIn("CAP_SYS_PTRACE", self.worker)
        self.assertEqual(self.worker.count("IPAddressAllow="), 1)
        self.assertIn("IPAddressAllow=127.0.0.53/32 192.0.2.19/32 192.0.2.20/32\n", self.worker)
        self.assertIn("ReadWritePaths="+plan.BASE+" "+self.source.state+" "+self.source.mailbox+" "+plan.LOCK+"\n",self.worker)

    def test_no_timer_or_shell(self):
        self.assertEqual(set(self.units), {adapter.CACHE,adapter.WORKER})
        for name,raw in self.units.items():
            lines = raw.decode().splitlines()
            self.assertEqual([s for s in lines if s.startswith("ExecStart=")],
                    ["ExecStart=/usr/bin/python3 -I -B -S /usr/local/lib/atstudio-backup/b1-owner/"
                     + self.pins.entry + "/entry.py " + self.pins.python + " " + self.pins.dependencies
                     + " " + self.pins.adapter + " " + name])
            for item in ("Restart=no","KillMode=control-group","ProtectSystem=strict","MemorySwapMax=0",
                         "ProtectControlGroups=yes","NoNewPrivileges=yes","IPAddressDeny=any"):
                self.assertIn(item, lines)
            self.assertNotIn("[Install]",lines)
            self.assertNotIn("[Timer]",lines)

    def test_cache_separation(self):
        self.assertIn("Wants="+adapter.CACHE,self.worker)
        self.assertIn("After="+adapter.WORKER,self.cache)
        self.assertIn("OpenFile=/sys/fs/cgroup/system.slice/"+adapter.WORKER+"/memory.reclaim:cache-reclaim",self.cache)
        for field in ("RefuseManualStart=yes","DynamicUser=yes","PrivateNetwork=yes","CapabilityBoundingSet="):
            self.assertIn(field,self.cache.splitlines())
        self.assertNotIn("IPAddressAllow",self.cache)
        self.assertNotIn("ReadWritePaths=",self.cache)
        for path in self.source.private_files:
            self.assertIn("-"+path,self.cache)

    def test_pid_and_mask(self):
        self.reject("db_pid",(110,True,0,1,5000000,"220"))
        for pid in (110,220):
            for member in ("mem","task"):
                self.assertIn(f"/proc/{pid}/{member}",self.worker)

    def test_non_host_or_local(self):
        self.reject("endpoints",((), ("127.0.0.1",), ("0.0.0.0/0",), ("::1",), ("ff00::1",),
                                 ("192.0.2.2","192.0.2.2"), ("192.0.2.2\nExecStart=other",)))
        self.reject("dns",((),("127.0.0.1",),("192.0.2.20",)))

    def test_wrong_roots(self):
        for field in ("state","mailbox","lock"):
            self.reject(field,("/",plan.BASE,"/var/lib/atstudio"))

    def test_private_path_injection(self):
        self.reject("private_files",tuple(("/etc/f1","/etc/f2",bad)
                    for bad in ("/etc/../evil","/etc/%i","/etc/a\nRestart=always","/etc/f1","/etc/./secret")))

    def test_invalid_dependencies(self):
        for key in ("python","dependencies","adapter","entry"):
            with self.assertRaises(ValueError):
                plan.render(self.source,replace(self.pins,**{key:"0"*64}))

    def test_interpreter_drift(self):
        for key in ("python","dependencies","adapter","entry"):
            observed = replace(self.pins,**{key:sha(b"unexpected")})
            with self.assertRaises(ValueError):
                plan.reconcile(self.source,self.pins,observed,self.units,self.hashes)

    def test_fragment_and_pin_drift(self):
        for name in self.hashes:
            changed = {**self.units,name:self.units[name]+b"\n"}
            for fragments, pins in ((changed,self.hashes),(self.units,{}),({},self.hashes),
                                      (self.units,{**self.hashes,name:"d"*64})):
                with self.assertRaises(ValueError):
                    plan.reconcile(self.source,self.pins,self.pins,fragments,pins)

    def test_pair(self):
        self.assertEqual("FRAGMENTS_MATCH", plan.reconcile(self.source,self.pins,self.pins,self.units,self.hashes))

    def entry_fixture(self, unit, *, missing=False, wrong=False, refused=False):
        self.enterContext(patch.object(sys, "path", list(sys.path)))
        path = entry.LIB / "b1-owner" / self.pins.entry / "entry.py"
        result = "HOLD" if refused else ("CACHE_EXITED" if unit == entry.CACHE else "REVIEW_REQUIRED")
        fake = f"def service(unit, **kwargs): return {result!r}".encode()
        data = {path:(HERE/"entry.py").read_bytes(), path.with_name("adapter.py"):fake,
                Path(sys.executable).resolve(strict=True):b"test-interpreter"}
        if not missing:
            data[entry.APPROVAL] = b"z"*64 if wrong else b"a"*64
        def reader(target, limit, private=False):
            self.assertEqual(private,target==entry.APPROVAL)
            return data[target]
        with patch.object(entry,"read",side_effect=reader), patch.object(entry,"packages") as pk:
            code = entry.checked_entry(path,(self.pins.python,self.pins.dependencies,sha(fake),unit))
            self.assertEqual(pk.call_count, int(unit == entry.WORKER))
            return code

    def test_worker_separate_pin(self):
        self.assertEqual(self.entry_fixture(entry.WORKER),"REVIEW_REQUIRED")

    def test_cache_without_pin(self):
        self.assertEqual(self.entry_fixture(entry.CACHE,missing=True),"CACHE_EXITED")

    def test_missing_and_invalid(self):
        with self.assertRaises(KeyError):
            self.entry_fixture(entry.WORKER,missing=True)
        with self.assertRaises(ValueError):
            self.entry_fixture(entry.WORKER,wrong=True)
        with self.assertRaises(ValueError):
            self.entry_fixture(entry.WORKER,refused=True)

    def test_packages(self):
        outer = HERE.parents[3]/"build/WI-20261213-ATS-017"
        outer.mkdir(exist_ok=True)
        self.assertEqual(outer.resolve(strict=True),outer)
        with tempfile.TemporaryDirectory(dir=outer) as fixture:
            root = Path(fixture)
            hashes = {}
            for name in ("boto3","botocore"):
                (root/name).mkdir()
                path = root/name/"__init__.py"
                path.write_bytes(b"pass")
                hashes[name+"/__init__.py"] = sha(b"pass")
            expected = sha(json.dumps(hashes,sort_keys=True,separators=(",",":")).encode())
            with patch.object(entry,"directory"),patch.object(entry,"read",side_effect=lambda p,n:p.read_bytes()):
                entry.packages(root,expected)
                path.write_bytes(b"pass ")
                with self.assertRaises(ValueError):
                    entry.packages(root,expected)
                path.write_bytes(b"pass")
                (root/"__pycache__").mkdir()
                with self.assertRaises(ValueError):
                    entry.packages(root,expected)


if __name__ == "__main__":
    unittest.main()
