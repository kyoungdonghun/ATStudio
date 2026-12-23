import os
import json
import subprocess
from pathlib import Path
import secrets
import shutil
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

import fixture

sys.path.insert(0,str(fixture.ROOT.parent/"sales_migration"))
import rehearse as r


class FixtureTests(unittest.TestCase):
    def test_refuse_extra_arguments(self):
        with patch.object(sys,"argv",["fixture.py","--rehearse","--port","3306"]),patch("subprocess.run") as shell:
            self.assertEqual(fixture.main(),2)
            shell.assert_not_called()

    def test_listener_owner(self):
        with tempfile.TemporaryDirectory() as folder:
            proc=Path(folder)
            (proc/"net").mkdir()
            (proc/"net/tcp6").write_text("local_address\n")
            fd=proc/"10/fd"
            fd.mkdir(parents=True)
            (fd/"1").touch()
            child=Mock(pid=10)
            child.poll.return_value=None
            tcp=proc/"net/tcp"
            tcp.write_text("local_address\n0: 0100007F:46A3 x 0A x x x x x 43")
            with patch("os.readlink",return_value="socket:[43]"):
                self.assertTrue(fixture.owned(child,18083,proc))
            with patch("os.readlink",return_value="socket:[44]"):
                self.assertFalse(fixture.owned(child,18083,proc))
            tcp.write_text("local_address\n0: 00000000:46A3 x 0A x x x x x 43")
            with self.assertRaises(RuntimeError):
                fixture.owned(child,18083,proc)
            tcp.write_text("local_address\n0: malformed")
            with self.assertRaises(RuntimeError):
                list(fixture.listeners(proc))

    @patch("fixture.subprocess.Popen")
    def test_own_process_cleaned_on_failure(self, start):
        child=start.return_value
        child.poll.return_value=None
        child.wait.return_value=0
        with self.assertRaises(RuntimeError):
            with fixture.managed(["synthetic"], Path.cwd()):
                raise RuntimeError()
        child.terminate.assert_called_once()
        child.wait.assert_called_once_with(20)

    @patch("fixture.subprocess.Popen")
    def test_timeout_or_unexpected_exit_never_passes(self, start):
        child=start.return_value
        child.poll.return_value=None
        child.wait.side_effect=[subprocess.TimeoutExpired("synthetic",20),-9]
        with self.assertRaises(subprocess.TimeoutExpired):
            with fixture.managed(["synthetic"],Path.cwd()):
                pass
        child.kill.assert_called_once_with()
        child.wait.assert_called_with(5)
        child.wait.side_effect=None
        child.wait.return_value=1
        with self.assertRaises(RuntimeError):
            with fixture.managed(["synthetic"],Path.cwd()):
                pass
        child.poll.return_value=0
        with self.assertRaises(RuntimeError):
            with fixture.managed(["synthetic"],Path.cwd()):
                pass

    @patch("fixture.subprocess.run")
    def test_both_configs_checked_warnings_hold(self, run):
        run.return_value.stderr=b"configuration file test is successful"
        run.return_value.stdout=b""
        cmd=fixture.check_proxy(Path.cwd())
        self.assertIn(str(fixture.NGINX),cmd)
        self.assertNotIn("-t",cmd)
        self.assertEqual(run.call_count,2)
        self.assertIn(str(fixture.ROOT/"bundle/nginx.conf"),run.call_args_list[0].args[0])
        run.return_value.stderr=b"nginx: [warn] warning"
        with self.assertRaises(RuntimeError):
            fixture.check_proxy(Path.cwd())

    @patch("fixture.owned", return_value=False)
    @patch("fixture.HTTPConnection")
    def test_stop_before_request_if_owner_changed(self, connection, owned):
        with self.assertRaises(RuntimeError):
            fixture.smoke(Path.cwd(), "synthetic", [(Mock(),18084)], Mock())
        connection.assert_not_called()

    @patch("fixture.owned",return_value=True)
    @patch("fixture.HTTPConnection")
    def test_full_smoke_and_false_successes(self, connection, owned):
        def response(status,body,**extra):
            payload=body if isinstance(body,bytes) else json.dumps({"data":body}).encode()
            obj=Mock(status=status)
            obj.read.return_value=payload
            obj.getheader.side_effect={"X-ATStudio-Sales-Mode":fixture.MODE,
                                       "Content-Length":str(len(payload)),**extra}.get
            return obj
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/"web").mkdir()
            (root/"web/index.html").write_bytes(b"page")
            audio=root/"public/tracks/audio/stream.mp3"
            audio.parent.mkdir(parents=True)
            audio.write_bytes(b"a"*1536+b"b"*1520+b"c"*16)
            def trial(failure):
                replies=[response(200,b"page"),response(200,{"sales":{
                    "phase":"RESTRICTED","environment":"TEST","releaseId":fixture.RELEASE,
                    "signupEnabled":False,"downloadsEnabled":False,"checkoutEnabled":False}})]
                for pos in (0,1536,3056):
                    start=0 if failure=="range" else pos
                    data=audio.read_bytes()[pos:pos+16]
                    replies.append(response(206,b"a"*16 if failure=="prefix" or failure=="tail" and pos==3056 else data,**{
                        "Content-Type":"audio/mpeg","Content-Range":f"bytes {start}-{start+15}/3072"}))
                denied=(b"<html>\r\n<head><title>404 Not Found</title></head>\r\n<body>\r\n"
                        b"<center><h1>404 Not Found</h1></center>\r\n"
                        b"<hr><center>nginx</center>\r\n</body>\r\n</html>\r\n")
                for user,role in ((2,"USER"),(1,"ADMIN")):
                    replies.extend([response(200,{"accessToken":"dummy"}),
                                    response(200,{"role":role,"id":1 if failure=="profile" else user,
                                                  "email":role.lower()+"@example.invalid"}),
                                    response(404,b"RIFF" if failure=="wavbody" else denied,
                                             **{"Content-Type":"audio/wav" if failure=="wav" else "text/html"}),
                                    response(204,b"")])
                connection.return_value.getresponse.side_effect=replies
                sessions=Mock(side_effect=["2","2" if failure=="logout" else "","1",""])
                fixture.smoke(root,"synthetic",[(Mock(),18084)],sessions)
            trial(None)
            for failure in ("range","prefix","tail","profile","wav","wavbody","logout"):
                with self.subTest(failure=failure), self.assertRaises(RuntimeError):
                    trial(failure)

    @unittest.skipUnless(os.name=="nt","Windows adapter only")
    def test_fresh_mysql_projection(self):
        with r.isolated() as (sql,root,port):
            schema=root/"schema"
            schema.mkdir()
            for source in [*r.DDL,r.ROOT/"src/main/resources/seed.sql"]:
                shutil.copyfile(source,schema/source.name)
            jar=r.ROOT/"build/sales-bundles"/fixture.RELEASE/"app.jar"
            password=fixture.bcrypt("java",jar,root,"At!"+secrets.token_hex(8))
            env=fixture.provision(sql,root,password,r.p,schema,port)
            self.assertEqual(env["ATS_11B_PORT"],port)
            self.assertTrue((root/"receipt").is_file())
            self.assertEqual(sql(f"SELECT COUNT(*) FROM {r.p.TARGET}.users"),"2")
            self.assertEqual(sql(f"SELECT COUNT(*) FROM {r.p.TARGET}.tracks"),"1")


if __name__=="__main__":
    unittest.main()

