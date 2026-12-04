"""Pure pre-upload tests. Native assertions are separately observed in the trial scope."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave

import native_fixture as fixture


class SyntheticInputs(unittest.TestCase):
    def test_seed_assets_and_overwrite_rejection(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            inventory = fixture.build_inputs(root)
            self.assertEqual(len(inventory),7)
            self.assertNotEqual(inventory["serving/public/"+fixture.ORIGINAL],inventory["serving/public/"+fixture.STREAM])
            self.assertIn(b'"trackIds":[1]', (root/"seed.sql").read_bytes())
            self.assertIn(fixture.ATTACHMENT.encode(),(root/"seed.sql").read_bytes())
            with self.assertRaisesRegex(ValueError,"collision"):
                fixture.build_inputs(root)
            with wave.open(io.BytesIO((root/"serving/public"/fixture.STREAM).read_bytes())) as stream:
                self.assertEqual((stream.getnchannels(),stream.getframerate(),stream.getnframes()),(1,8000,16000))

    def test_numeric_ceiling_rejects_unbounded_or_oversized_values(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root/"cpu.max"
            for value in ("max 100000", "100001 100000", "0 100000", "20000 100000"):
                path.write_text(value)
                with self.assertRaises(ValueError):
                    fixture.quota_max(root,.1)
            path.write_text("10000 100000")
            self.assertEqual(fixture.quota_max(root,.1),[10000,100000])
            for value in ("max","0","2048"):
                path.write_text(value)
                with self.assertRaises(ValueError):
                    fixture.hard_limit(path,1024)

    def test_http_oracle_rejects_wrong_bytes_and_result_leaks(self):
        audio = fixture.wav(16)
        good_track = {"title": fixture.TITLE, "artistName":"Fixture Artist",
                      "tags":[{"name":fixture.TAG,"type":"INSTRUMENT"}]}

        def reply(route, headers=None):
            if route=="/api/tracks":
                return 200,None,json.dumps({"dataList":[{"id":1}]}).encode()
            if route=="/api/tracks/1":
                return 200,None,json.dumps({"data":good_track}).encode()
            if route=="/uploads/"+fixture.COVER:
                return 200,None,fixture.thumbnail()
            if route=="/api/tracks/1/stream":
                first,last = map(int,headers["Range"].removeprefix("bytes=").split("-"))
                return 206,f"bytes {first}-{last}/{len(audio)}",audio[first:last+1]
            return 404,None,b""

        with patch.object(fixture,"request",side_effect=reply):
            self.assertEqual(fixture.check_http()["ranges_verified"],3)
        for target in ("/uploads/"+fixture.ATTACHMENT,"/api/tracks/2/stream","/api/tracks/1/stream"):
            def wrong(route, headers=None):
                return (200,None,b"unexpected") if route==target else reply(route,headers)
            with patch.object(fixture,"request",side_effect=wrong), self.assertRaises(ValueError):
                fixture.check_http()


if __name__=="__main__":
    unittest.main()
