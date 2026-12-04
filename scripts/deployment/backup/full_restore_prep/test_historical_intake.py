"""Exercise the restore stream without touching any real repository or data."""
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import historical_intake as intake


def metadata(body):
    return {"type": "file", "size": len(body), "sha256": hashlib.sha256(body).hexdigest()}


def tar(rows):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as out:
        for name, kind, body in rows:
            member = tarfile.TarInfo(name)
            member.type = kind
            if kind == tarfile.REGTYPE:
                member.size = len(body)
            if kind in (tarfile.LNKTYPE, tarfile.SYMTYPE):
                member.linkname = "/original"
            out.addfile(member, io.BytesIO(body) if member.size else None)
    return io.BytesIO(buffer.getvalue())


class IntakeTest(unittest.TestCase):
    def test_real_restic_single_tar_and_pinned_inventory(self):
        binary = os.environ.get("ATS_SYNTH_RESTIC") or shutil.which("restic")
        if not binary:
            self.skipTest("restic executable unavailable")
        binary = str(Path(binary).resolve(strict=True))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            home = root / "source"
            home.mkdir()
            song = home / "악기 공백.wav"
            content = bytes(range(256)) * 8700
            song.write_bytes(content)
            pwd = root / "pass"
            pwd.write_text("only-a-local-synthetic-fixture", encoding="ascii")
            env = {**os.environ, "RESTIC_REPOSITORY": str(root/"repo"), "RESTIC_PASSWORD_FILE": str(pwd)}
            base = [binary, "--no-cache", "--no-lock"]
            def run(*args):
                return subprocess.run(base + list(args), env=env, cwd=home, capture_output=True,
                                      check=True, timeout=120).stdout
            run("init")
            msg = run("backup", "--json", ".")
            snap = [json.loads(line)["snapshot_id"] for line in msg.splitlines()
                    if json.loads(line).get("message_type") == "summary"][0]
            listing = run("ls", "--json", snap)
            key = "/" + song.name
            files = {key: metadata(content)}
            intake.check_listing(listing, snap, files)
            with self.assertRaises(intake.Refused):
                intake.check_listing(listing, "0" * 64, files)
            stream = run("dump", "--archive", "tar", snap, "/")
            q = root / "q"
            intake.receive(io.BytesIO(stream), q, files)
            intake.verify_quarantine(q, files)

    def test_malformed_names_links_sizes_and_duplicates(self):
        files = {"/clip": metadata(b"abc")}
        good = ("clip", tarfile.REGTYPE, b"abc")
        for rows in ([(name, tarfile.REGTYPE, b"abc")] for name in
                     ("../clip", "/tmp/../clip", "//clip", "a//clip", "clip\\x", "clip\n")):
            with tempfile.TemporaryDirectory() as root, self.assertRaises(intake.Refused):
                intake.receive(tar(rows), Path(root)/"q", files)
        for rows in ([good, good], [("clip", tarfile.SYMTYPE, b"")], [("clip", tarfile.LNKTYPE, b"")],
                     [("clip", tarfile.FIFOTYPE, b"")], [("clip", tarfile.REGTYPE, b"xyz")],
                     [("clip", tarfile.REGTYPE, b"ab")], [("extra/", tarfile.DIRTYPE, b"")], []):
            with tempfile.TemporaryDirectory() as root, self.assertRaises(intake.Refused):
                intake.receive(tar(rows), Path(root)/"q", files)

    def test_serving_projection_does_not_inherit_unmapped_release_files(self):
        refs = [{"root":"PUBLIC","key":"음원/한 곡.wav","required":True,"present":True},
                {"root":"PRIVATE","key":"note.txt","required":True,"present":True},
                {"root":"PRIVATE","key":"missing.txt","required":False,"present":False}]
        all_data = {"/p/음원/한 곡.wav": b"music", "/v/note.txt": b"private",
                    str(intake.CAPTURE/"references.json"): intake.canonical({"refs":refs}),
                    str(intake.RELEASE/"app.jar"): b"test-jar", str(intake.RELEASE/"extra"): b"hidden",
                    str(intake.CAPTURE/"database.sql"): b"synthetic SQL"}
        files = {key: metadata(body) for key, body in all_data.items()}
        manifest = intake.canonical({"manifest_sha256":files[str(intake.CAPTURE/"references.json")]["sha256"],
                                     "members":files})
        files = intake.expected_files(manifest)
        all_data[str(intake.CAPTURE/"manifest.json")] = manifest
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base/"reader-input").mkdir()
            (base/"reader-input"/"manifest.json").write_bytes(manifest)
            q = base/"quarantine"
            intake.receive(tar([(k,tarfile.REGTYPE,v) for k,v in all_data.items()]), q, files)
            intake.verify_quarantine(q,files)
            result = intake.project(base,q,{"public_root":"/p","private_root":"/v","schema":"sample",
                                   "tables":["tracks"],"snapshot_id":"1"*64,"manifest_sha256":intake.plan.sha(manifest)},files)
            self.assertEqual(result["projection_files"], 4)
            self.assertEqual((base/"serving/public/음원/한 곡.wav").read_bytes(),b"music")
            self.assertEqual((base/"restored.sql").read_bytes(),b"synthetic SQL")
            self.assertEqual(json.loads((base/"restored-input.json").read_bytes())["dump_sha256"],
                             metadata(b"synthetic SQL")["sha256"])
            self.assertFalse((base/"serving/extra").exists())
            self.assertFalse((base/"serving/private/missing.txt").exists())
            tampered = q/"v/note.txt"
            tampered.chmod(0o600)
            tampered.write_bytes(b"tamper")
            with self.assertRaises(intake.Refused):
                intake.verify_quarantine(q,files)
            # Allow unprivileged POSIX test runners to remove the immutable synthetic trees.
            for parent, _, _ in os.walk(base):
                Path(parent).chmod(0o700)
