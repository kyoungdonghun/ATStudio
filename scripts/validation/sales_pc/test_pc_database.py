"""Only newly created synthetic directories are exercised."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts.validation.sales_pc import pc_database as db


class TestFixture(TestCase):
    def setUp(self):
        self.folder = TemporaryDirectory(prefix="ats-pc15-synthetic-")
        self.addCleanup(self.folder.cleanup)
        self.outer = Path(self.folder.name).resolve()
        self.root = self.outer/"owned"
        self.root.mkdir()
        self.state = self.root/"database"
        native = db.subprocess.run([db.PW,"-NoProfile","-NonInteractive","-Command","""
$ErrorActionPreference='Stop'
$p=$env:ATS_TEST_FOLDER
$acl=Get-Acl -LiteralPath $p
$acl.SetAccessRuleProtection($true,$false)
$me=[Security.Principal.WindowsIdentity]::GetCurrent().User
$acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new(
    $me,'FullControl','ContainerInherit,ObjectInherit','None','Allow'))
Set-Acl -LiteralPath $p -AclObject $acl
"""],env=dict({k:db.os.environ[k] for k in ("SystemRoot","TEMP","TMP")},ATS_TEST_FOLDER=str(self.root)),
                                 capture_output=True,timeout=20)
        self.assertEqual(native.returncode,0)
        override = patch.object(db,"location",return_value=self.state)
        override.start()
        self.addCleanup(override.stop)

    def test_wrong_root_or_reuse(self):
        with self.assertRaises(RuntimeError), db.trial_database(self.outer):
            self.fail()
        self.state.mkdir()
        with self.assertRaises(FileExistsError), db.trial_database(self.state):
            self.fail()

    def test_retained_and_compared(self):
        outside = self.outer/"other"
        outside.write_bytes(b"unchanged")
        with self.assertRaisesRegex(ValueError, "pending comparison"):
            with db.trial_database(self.state) as fx:
                self.assertEqual(fx["sql"]("SELECT COUNT(*) FROM users"),"2")
                self.assertNotIn("LOGIN",fx)
                self.assertEqual(fx["sql"]("SELECT COUNT(*) FROM users WHERE password='!pc15-disabled'"),"2")
                self.assertEqual(fx["sql"]("SELECT CURRENT_USER()"),"pc_review@127.0.0.1")
                self.assertEqual(fx["sql"]("SELECT release_id FROM ats11b_control.launch"),db.RELEASE)
                self.assertEqual(fx["sql"]("SELECT COUNT(*) FROM billing_mail_notices"),"0")
                self.assertNotIn(fx["PASSWORD"].encode(),(self.state/"review.dpapi").read_bytes())
                with self.assertRaises(RuntimeError):
                    fx["sql"]("SELECT 1; SELECT 2")
                raise ValueError("pending comparison")
        self.assertTrue((self.state/"closed").is_file())
        with self.assertRaises(RuntimeError):
            fx["sql"]("SELECT 1")
        with self.assertRaises(FileNotFoundError):
            db.cleanup_database(self.state)
        (self.root/"matched").write_bytes(db.MATCH)
        mail = self.root/"mail"
        mail.mkdir()
        for name in ("verification.claim","verification.accepted","receipt.claim"):
            (mail/name).write_bytes(b"1")
        with self.assertRaises(FileNotFoundError):
            db.cleanup_database(self.state)
        (mail/"receipt.accepted").write_bytes(b"1")
        extra = self.state/"other"
        extra.write_bytes(b"preserve")
        with self.assertRaises(RuntimeError):
            db.cleanup_database(self.state)
        self.assertEqual(extra.read_bytes(),b"preserve")
        extra.unlink()
        db.cleanup_database(self.state)
        self.assertFalse(self.state.exists())
        self.assertEqual(outside.read_bytes(),b"unchanged")
