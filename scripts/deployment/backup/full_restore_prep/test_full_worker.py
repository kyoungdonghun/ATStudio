"""Regression checks for the real-data runner. All inputs are fabricated."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import full_stage
import full_worker as worker
import native_stage


SQL=b"""/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
CREATE DATABASE /*!32312 IF NOT EXISTS*/ `clone_test` /*!40100 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci */ /*!80016 DEFAULT ENCRYPTION='N' */;
USE `clone_test`;
CREATE TABLE `tracks` (`id` bigint, `value` blob) ENGINE=InnoDB;
LOCK TABLES `tracks` WRITE;
/*!40000 ALTER TABLE `tracks` DISABLE KEYS */;
INSERT INTO `tracks` VALUES (1,0x01FFA2);
INSERT INTO `tracks` VALUES (-9.2e-10,'a;literal');
/*!40000 ALTER TABLE `tracks` ENABLE KEYS */;
UNLOCK TABLES;
"""


class Checks(unittest.TestCase):
    def test_classifier_and_row_comparison(self):
        worker.classify(SQL,"clone_test",["tracks"])
        self.assertEqual(worker.restore.compare_sql(SQL,b"-- date\n"+SQL,"clone_test",["tracks"])["rows"]["tracks"],2)
        for old,new in ((b"0x01FFA2",b"NOW()"), (b"LOCK TABLES `tracks` WRITE",b"LOCK TABLES `foreign` WRITE"),
                        (b"ENGINE=InnoDB",b"ENGINE=InnoDB AS SELECT 1"),(b"DEFAULT ENCRYPTION='N'",b"nonstandard flag")):
            with self.assertRaises(Exception): worker.classify(SQL.replace(old,new),"clone_test",["tracks"])
        with self.assertRaises(Exception): worker.restore.compare_sql(SQL,SQL.replace(b"0x01FFA2",b"0x01FFA1"),"clone_test",["tracks"])

    def test_import_account_scopes_database_even_with_an_underscore(self):
        self.assertIn(r"ON `ats\_test`.*",worker.importer_grant("ats_test",b"0"))
        literal=worker.importer_grant("ats_test",b"1")
        self.assertIn("ON `ats_test`.*",literal)
        self.assertNotIn("GRANT OPTION",literal)
        self.assertNotIn("FILE",literal)
        with self.assertRaises(ValueError): worker.importer_grant("ats%test",b"0")

    def test_overscoped_grants_are_rejected_even_under_server_read_only(self):
        user=b"`atsrestoreapp`@`127.0.0.1`"
        grants=b"GRANT USAGE ON *.* TO "+user+b"\nGRANT SELECT ON `a`.`t` TO "+user
        worker.verify_grants(grants,"a",["t"])
        with self.assertRaisesRegex(ValueError,"GRANT_SCOPE"):
            worker.verify_grants(grants.replace(b"GRANT SELECT",b"GRANT SELECT, UPDATE"),"a",["t"])

    def test_decoder_links_allow_only_two_versioned_distribution_libraries(self):
        libdir=Path("/usr/lib/x86_64-linux-gnu")
        for name in ("blas","lapack"):
            valid=libdir/name/("lib"+name+".so.3.12.0")
            self.assertTrue(full_stage.permitted_decoder_target(name,libdir,valid))
            for wrong in (Path("/etc/passwd"),libdir/"else"/valid.name,valid.parent/"libother.so.3.0",
                          valid.parent/"libblas.so.3.tmp"):
                self.assertFalse(full_stage.permitted_decoder_target(name,libdir,wrong))

    def test_decoder_follows_only_the_fixed_intermediate(self):
        libdir=Path("/usr/lib/x86_64-linux-gnu")
        inter=libdir/"blas/libblas.so.3"
        from types import SimpleNamespace
        with patch.object(Path,"lstat",return_value=SimpleNamespace(st_uid=0)), patch.object(Path,"is_symlink",return_value=True):
            with patch.object(Path,"readlink",return_value=Path("libblas.so.3.12.0")):
                self.assertEqual(full_stage.decoder_library_target("blas",libdir,inter),inter.parent/"libblas.so.3.12.0")
            with patch.object(Path,"readlink",return_value=Path("/etc/passwd")),self.assertRaises(RuntimeError):
                full_stage.decoder_library_target("blas",libdir,inter)

    def test_isolated_role_inputs(self):
        trial="b"*32
        base=Path("/var/lib/atstudio-restore-lab")/trial
        n=native_stage.identifiers(trial)
        units=full_stage.definitions(base,trial,["/usr/bin/mysqldump"],"custom_example")
        self.assertIn("/custom_example?serverTimezone=",units[n["app"]])
        self.assertIn("full_worker.py import ",units[n["db"]])
        self.assertIn("full_worker.py probe ",units[n["probe"]])
        self.assertNotIn("/restored.sql",units[n["probe"]]+units[n["app"]])
        self.assertNotIn("/setup.sql",units[n["app"]]+units[n["probe"]])
        self.assertNotIn("seed-all.sql",units[n["db"]])
        for role in ("db","app","probe"):
            self.assertIn("PrivateNetwork=yes",units[n[role]])
            self.assertIn("CapabilityBoundingSet=\n",units[n[role]])
            self.assertIn("full_worker.py scratch-"+role,units[n[role]])
        self.assertIn("MemoryMax=3G",units[n["slice"]])

    def test_ranges_come_from_selected_media(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            body=bytes(range(251))*17
            (root/"sample.mp3").write_bytes(body)
            def response(route,limit,headers):
                start,end=map(int,headers["Range"].split("=")[1].split("-"))
                return 206,f"bytes {start}-{end}/{len(body)}",body[start:end+1]
            with patch.object(worker,"get",side_effect=response):
                worker.playback(root,"sample.mp3",5)
            with patch.object(worker,"get",return_value=(206,None,b"x"*256)),self.assertRaisesRegex(ValueError,"RANGE"):
                worker.playback(root,"sample.mp3",5)
            for key in ("../secret","/outside","dir//x"):
                with self.assertRaisesRegex(ValueError,"STREAM_KEY"): worker.playback(root,key,5)
