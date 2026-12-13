"""Offline negative controls for the B2 media rehearsal. No database or sockets."""

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b2_media_roundtrip as media


class MediaChecks(unittest.TestCase):
    """Exercise the same assertions used on real restored bytes."""

    def work(self) -> Path:
        """Confine generated test inputs to the WI folder."""
        media.OUTPUT.mkdir(parents=True, exist_ok=True)
        self.assertEqual(media.OUTPUT.resolve(), media.OUTPUT)
        temp = tempfile.TemporaryDirectory(dir=media.OUTPUT, prefix="negative-")
        work = Path(temp.name).resolve()
        self.assertEqual(work.parent, media.OUTPUT)
        self.addCleanup(temp.cleanup)
        return work

    def test_jobs_and_wrong_table_total_rejected(self) -> None:
        rows = dict(media.ROWS, billing_mail_notices=0, payment_orders=0)
        rows.update({f"unused{i}": 0 for i in range(52 - len(rows))})
        media.check_db({"tables": 52, "rows": rows})
        for name in ("billing_mail_notices", "payment_orders", "tracks"):
            with self.subTest(name=name), self.assertRaisesRegex(RuntimeError, "population"):
                media.check_db({"tables": 52, "rows": {**rows, name: rows[name] + 1}})
        with self.assertRaisesRegex(RuntimeError, "table total"):
            media.check_db({"tables": 43, "rows": rows})

    def test_manifest_requires_inactive_track_and_private_file(self) -> None:
        refs = [dict(root="PUBLIC", key=key, present=True, required=True) for key in
                (media.ORIGINAL, media.MP3, media.COVER, media.INACTIVE, media.INACTIVE_MP3)]
        refs.append(dict(root="PRIVATE", key=media.PRIVATE, present=True, required=True))
        media.check_references(refs)
        for wrong in (refs[:-1], refs[0:3] + refs[4:], refs + [refs[0]],
                      refs[:-1] + [{**refs[-1], "required": False}],
                      refs[:-1] + [{**refs[-1], "present": False}],
                      refs[:-1] + [{**refs[-1], "root": "PUBLIC"}]):
            with self.assertRaisesRegex(RuntimeError, "reference mismatch"):
                media.check_references(wrong)

    def test_changed_and_missing_private_bytes(self) -> None:
        root = self.work()
        private = root / "private" / media.PRIVATE
        private.parent.mkdir(parents=True)
        private.write_bytes(media.NOTE)
        expected = {private.relative_to(root).as_posix(): media.lab.sha(private)}
        media.lab.verify_tree(root, expected)
        private.write_bytes(b"damaged")
        with self.assertRaisesRegex(RuntimeError, "manifest mismatch"):
            media.lab.verify_tree(root, expected)
        private.unlink()
        with self.assertRaisesRegex(RuntimeError, "manifest mismatch"):
            media.lab.verify_tree(root, expected)

    def test_readback_failure_never_publishes_or_releases(self) -> None:
        work = self.work()
        tree = work / "tree"
        refs = [dict(root="PUBLIC", key=key, present=True, required=True) for key in
                (media.ORIGINAL, media.MP3, media.COVER, media.INACTIVE, media.INACTIVE_MP3)]
        refs.append(dict(root="PRIVATE", key=media.PRIVATE, present=True, required=True))
        raw = media.encoded({"refs": refs})
        for name in ["app.jar", "database.sql",
                     *(row["root"].lower() + "/" + row["key"] for row in refs)]:
            path = tree / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"test")
        mailbox = Mock()
        mailbox.request.side_effect = [
            {"status": "EMPTY"}, {"status": "FROZEN", "manifest_sha256": media.digest(raw)},
            {"status": "FROZEN"}, {"status": "PINNED", "manifest_sha256": media.digest(raw),
                                    "dump_sha256": media.digest(b"test")},
            {"status": "PINNED"}]
        mailbox.reference_manifest.return_value = raw, {"refs": refs}
        with patch.object(media.lab, "dump", return_value=b"test"), \
                patch.object(media.lab, "compare_sql"), patch.object(media, "check_db"), \
                patch.object(media, "roundtrip", side_effect=RuntimeError("readback failed")), \
                patch("builtins.print"), self.assertRaisesRegex(RuntimeError, "readback failed"):
            media.capture_release(work, {}, tree, Path("unused"), [], mailbox)
        mailbox.publish_receipt.assert_not_called()
        self.assertEqual([call.args[0] for call in mailbox.request.call_args_list],
                         ["STATUS", "FREEZE", "REFERENCES", "SEAL", "STATUS"])

    def test_java_socket_policy_without_connecting(self) -> None:
        work = self.work()
        policy = work / "FixtureSockets.java"
        policy.write_text(media.GUARD, encoding="ascii")
        probe = work / "Probe.java"
        probe.write_text("""
@SuppressWarnings("removal")
public class Probe {
    private static void denied(Runnable test) {
        try { test.run(); throw new AssertionError(); }
        catch (SecurityException expected) { }
    }
    public static void main(String[] args) {
        SecurityManager guard = System.getSecurityManager();
        guard.checkConnect("127.0.0.1", 22333);
        guard.checkListen(22444);
        denied(() -> guard.checkConnect("127.0.0.1", 19125));
        denied(() -> guard.checkConnect("example.invalid", -1));
        denied(() -> guard.checkConnect("192.0.2.1", 443));
        denied(() -> guard.checkListen(11111));
        denied(() -> guard.checkAccept("192.0.2.1", 22444));
        denied(() -> guard.checkExec("dummy"));
        System.out.print("PASS");
    }
}
""", encoding="ascii")
        env = dict(media.lab.env_for(work), FIXTURE_MACHINE="synthetic")
        java = media.lab.JAVA
        media.lab.run([java.with_name("javac.exe"), "-proc:none", policy, probe], work, env)
        outcome = media.lab.run([java, f"-Xbootclasspath/a:{work}",
                                 "-Djava.security.manager=FixtureSockets",
                                 "-Dfixture.db=22333", "-Dfixture.web=22444", "Probe"], work, env)
        self.assertEqual(outcome, b"PASS")

    def test_http_positive_and_negative_controls(self) -> None:
        tags = [{"name": media.TAG, "type": "INSTRUMENT", "id": 1}]
        item = {"id": 1, "title": media.TITLE, "duration": 2,
                "artistName": "Fixture Artist", "tags": tags}
        audio = bytes(range(251)) * 9

        def reply(port: int, path: str, headers: dict | None = None) -> tuple:
            self.assertEqual(port, 1)
            if path == "/api/tracks":
                return 200, {}, json.dumps({"dataList": [item]}).encode()
            if path == "/api/tracks/1":
                return 200, {}, json.dumps({"data": item}).encode()
            if path.startswith("/api/tags"):
                return 200, {}, json.dumps({"dataList": tags if bad != "tags" else []}).encode()
            if path == "/uploads/" + media.COVER:
                return 200, {}, b"png"
            if path == "/api/questions/1/attachments/1":
                return (200, {}, media.NOTE) if bad == "private" else (401, {}, b"")
            if path == "/api/tracks/2/stream" and bad == "disabled":
                return 200, {}, audio
            if path != media.STREAM:
                return 404, {}, b""
            if not headers:
                return 200, {"content-type": "audio/mpeg"}, audio
            span = headers["Range"].removeprefix("bytes=")
            if span.endswith("-"):
                return (200 if bad == "past" else 416), {
                    "content-range": f"bytes */{len(audio)}"}, b""
            start, end = map(int, span.split("-"))
            data = audio[start:end+1]
            if bad == f"offset-{start}":
                data = bytes([data[0] ^ 1]) + data[1:]
            return 206, {"content-range": f"bytes {span}/{len(audio)}",
                         "accept-ranges": "bytes", "content-length": "256"}, data

        with patch.object(media.lab, "http", side_effect=reply), \
                patch.object(Path, "read_bytes", return_value=b"png"):
            bad = ""
            self.assertEqual(len(media.check_http(1, Path("."), audio)["ranges_206"]), 3)
            for bad in ("tags", "private", "disabled", "past", "offset-0",
                        f"offset-{len(audio)//2}", f"offset-{len(audio)-256}"):
                with self.subTest(corruption=bad), self.assertRaises(RuntimeError):
                    media.check_http(1, Path("."), audio)


if __name__ == "__main__":
    unittest.main()
