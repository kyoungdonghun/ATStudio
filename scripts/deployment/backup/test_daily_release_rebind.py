"""Finite-schedule handover with two real synthetic ledger entries and a simulated backend."""
from pathlib import Path
import hashlib
import io
import json
import sys
import unittest
from unittest.mock import patch
import zipfile

import online_scheduled_dispatch as sched
import test_daily_attached as base
from backup_protocol import encoded, GateError

NATIVE=Path(__file__).resolve().parent/"daily_native"
sys.path.insert(0,str(NATIVE))
import release_bundle as bundles
import release_history as history
import commission_release as install


class Handover(unittest.TestCase):
    def setUp(self):
        self.fixture=base.DailyTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.f=self.fixture
        for day in (0,1):
            self.f.setup_day(day)
            self.f.run_daily()
        self.ledger=self.f.ledger_dir
        self.original=(self.ledger/"identity.json").read_bytes()
        self.identity=json.loads(self.original)
        prior={p.name[8:]:self.identity["policy_sha256"] for p in self.ledger.glob("attempt-*")}
        self.rows=history.inspect_history(self.ledger,self.identity,prior,{})
        self.f.config["daily_release_history"]=dict(anchor=self.identity,attempts=self.rows)
        self.f.policy=sched.make_daily_policy("ats-pilot-20261205","2026-12-05",self.f.config,self.f.pins)
        self.assertNotEqual(self.identity["policy_sha256"],hashlib.sha256(encoded(self.f.policy)).hexdigest())
        content=bundles.package("candidate",encoded({"source":bundles.OLD_JAR,"release":bundles.NEW_JAR}))
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            modules={n:z.read(n) for n in z.namelist()}
        for name,h in json.loads(modules["custody.json"]).items():self.assertEqual(hashlib.sha256(modules[name]).hexdigest(),h)
        namespace=dict(sched.__dict__)
        exec(compile(modules["online_scheduled_dispatch.py"],"bundle/online_scheduled_dispatch.py","exec"),namespace)
        p=patch.object(sched,"_dispatch",namespace["_dispatch"]);p.start();self.addCleanup(p.stop)

    def test_same_seven_dates_and_original_bytes(self):
        for day in range(2,7):
            self.f.setup_day(day);self.f.run_daily()
        self.assertEqual((self.ledger/"identity.json").read_bytes(),self.original)
        for rid,entry in self.rows.items():
            p=self.ledger/("attempt-"+rid)
            self.assertEqual(history.sha((p/"claim.json").read_bytes()),entry["claim_sha256"])
            self.assertEqual(history.sha((p/"result.json").read_bytes()),entry["result_sha256"])
        self.assertEqual(len(list(self.ledger.glob("attempt-*"))),7)
        with self.assertRaisesRegex(GateError,"ATTEMPT_BUDGET_EXHAUSTED"):self.f.run_daily()

    def test_old_config_claim_replacement_is_rejected(self):
        p=next(self.ledger.glob("attempt-*/claim.json"));claim=json.loads(p.read_bytes())
        claim["config_sha256"]="f"*64;p.write_bytes(encoded(claim))
        self.f.setup_day(2)
        with self.assertRaisesRegex(ValueError,"PAST_CLAIM_DRIFT"):self.f.run_daily()
        self.assertEqual(len(list(self.ledger.glob("attempt-*"))),2)

    def test_uncertain_or_missing_day_never_becomes_new_budget(self):
        p=next(self.ledger.glob("attempt-*/result.json"));p.unlink()
        self.f.setup_day(2)
        with self.assertRaises((OSError,GateError,ValueError)):self.f.run_daily()
        self.assertEqual(len(list(self.ledger.glob("attempt-*"))),2)

    def test_candidate_and_second_fallback_preserve_two_original_claims(self):
        self.assertTrue(install.allowed_predecessor("candidate",install.PACKAGES["rollback"]))
        for prior in ("rollback","candidate"):
            self.assertTrue(install.allowed_predecessor("fallback",install.PACKAGES[prior]))
        for target in ("candidate","rollback","fallback"):
            self.assertFalse(install.allowed_predecessor(target,install.PACKAGES[target]))
            self.assertFalse(install.allowed_predecessor(target,"0"*64))
        self.assertFalse(install.allowed_predecessor("candidate",install.PACKAGES["fallback"]))
        for previous_role in ("rollback","candidate"):
            inherited=history.inspect_history(self.ledger,self.identity,
                {rid:row["policy_sha256"] for rid,row in self.rows.items()},self.rows)
            self.assertEqual(inherited,self.rows)
        unit=("ExecStart=/usr/bin/python3 -s -B "+str(install.LIB/install.PACKAGES["rollback"]/"daily_job.py")+"\n").encode()
        self.assertEqual(install.worker_code(unit),install.LIB/install.PACKAGES["rollback"])
        with self.assertRaises(ValueError):install.worker_code(unit+unit)
