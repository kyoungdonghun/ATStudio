import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from escrow_witness import verify
from witness import Hold


class EscrowCopyTest(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        base=Path(temp.name).resolve()
        self.state=base/"before.json";self.vault=base/"escrow";self.vault.mkdir();self.index=base/"escrow.index"
        self.key="PUBLIC/tracks/a.wav";content=b"local synthetic bytes";sha=hashlib.sha256(content).hexdigest()
        self.file=self.vault/hashlib.sha256(self.key.encode()).hexdigest()
        self.file.write_bytes(content)
        self.index.write_bytes(("PUBLIC\t"+b"tracks/a.wav".hex()+"\t"+str(len(content))+"\t"+sha+"\n").encode())
        self.state.write_text(json.dumps({"planned":{"reasons":{"7":"RECOVERED_NEW_DELETE"},"delete":[self.key]},
           "snapshot":{"refs":{},"files":{self.key:[len(content),sha]}}}),encoding="utf-8")
    def verify(self):return verify(self.state,self.vault,self.index,False)
    def test_byte_exact_independent_copy(self):
        result=self.verify();self.assertEqual(result["files"],1);self.assertFalse(result["durableMedia"])
    def test_same_size_changed_content(self):
        self.file.write_bytes(b"X"*self.file.stat().st_size)
        with self.assertRaisesRegex(Hold,"ESCROW_DIGEST"):self.verify()
    def test_referenced_member_or_unexpected_copy(self):
        (self.vault/"unknown").write_bytes(b"x")
        with self.assertRaisesRegex(Hold,"ESCROW_INDEX"):self.verify()
        (self.vault/"unknown").unlink();s=json.loads(self.state.read_bytes())
        s["snapshot"]["refs"][self.key]=["TRACK"];self.state.write_text(json.dumps(s))
        with self.assertRaisesRegex(Hold,"ESCROW_REFERENCED_MEMBER"):self.verify()
