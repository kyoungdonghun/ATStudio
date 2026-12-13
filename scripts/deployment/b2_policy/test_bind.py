"""Synthetic local tests. No use of operational configuration."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bind


def fixture():
    # Approximate WI007 lengths. This content is meaningless outside the isolated tests.
    contact = "policy@example.invalid"
    when = "2026-12-13"
    sizes = dict(terms=19857, notice=10891, privacy=1029, marketing=782)
    labels = dict(terms="b2-t.1", privacy="b2-p.1", marketing="b2-m.1")
    docs = {}
    for k in bind.KEYS:
        t = "\n".join(["AT.M 합성 시험", *bind.TOPICS[k], when, contact, "한글・영문 30일 '표시' & <검사> #"])
        t += "\n" + "가" * (sizes[k] - len(t) - 2) + "끝"
        docs[k] = t.encode()
    return dict(bodies=docs, labels=labels, contact=contact, effective=when, valid_days=30)


class BindTest(unittest.TestCase):
    def setUp(self):
        self.args = fixture()
        self.m = bind.review(**self.args)
        self.env = bind.bind(**self.args, approved_digest=self.m["digest"])
        self.caps = {k: dict(text=self.args["bodies"][k].decode(), version=v)
                     for k, v in self.m["versions"].items()}

    def test_independent_roles_roundtrip(self):
        self.assertEqual(len(self.env), 8)
        self.assertFalse(any("NOTICE" in k for k in self.env))
        self.assertEqual(self.env["APP_CONSENT_POLICY_PRIVACY_COLLECTION_AND_USE_TEXT"],
                         self.caps["privacy"]["text"])
        bind.verify_public(self.m, self.caps, self.args["bodies"]["notice"])

    def test_changed(self):
        for k in bind.KEYS:
            altered = deepcopy(self.args)
            altered["bodies"][k] += b"\n"
            with self.assertRaises(bind.Hold):
                bind.bind(**altered, approved_digest=self.m["digest"])

    def test_choice(self):
        for key, value in (("valid_days", 0), ("valid_days", -1), ("valid_days", True),
                           ("valid_days", 36501), ("contact", "other@example.invalid"),
                           ("effective", "2026-12-12"), ("effective", "not-a-date")):
            with self.assertRaises(bind.Hold):
                bind.bind(**{**self.args, key: value}, approved_digest=self.m["digest"])

    def test_draft_and_interpolation(self):
        for suffix in ("비공개 검토본", "확정 필요", "\r", "\x00", "\ufeff", "${NAME}", "#{name}"):
            modified = deepcopy(self.args)
            modified["bodies"]["terms"] += suffix.encode()
            with self.assertRaises(bind.Hold):
                bind.review(**modified)

    def test_missing_role(self):
        for k in bind.KEYS:
            altered = deepcopy(self.args)
            del altered["bodies"][k]
            with self.assertRaises(bind.Hold):
                bind.review(**altered)

    def test_hidden_extra(self):
        self.args["bodies"]["internal"] = b"review"
        with self.assertRaises(bind.Hold):
            bind.review(**self.args)

    def test_wrong_assignment(self):
        self.args["bodies"]["privacy"] = self.args["bodies"]["notice"]
        with self.assertRaises(bind.Hold):
            bind.review(**self.args)

    def test_either_label_or_digest(self):
        for label in ["", "X" * 36, "@bad", "new", "v 1"]:
            self.args["labels"]["privacy"] = label
            with self.assertRaises(bind.Hold):
                bind.bind(**self.args, approved_digest=self.m["digest"])

    def test_mismatched_public(self):
        for k in bind.FIELDS:
            for field in ("text", "version"):
                altered = deepcopy(self.caps)
                altered[k][field] += "!"
                with self.assertRaises(bind.Hold):
                    bind.verify_public(self.m, altered, self.args["bodies"]["notice"])
        with self.assertRaises(bind.Hold):
            bind.verify_public(self.m, self.caps, b"changed")
        with self.assertRaises(bind.Hold):
            bind.verify_public(dict(self.m, versions={}), self.caps, b"any")


if __name__ == "__main__":
    unittest.main()
