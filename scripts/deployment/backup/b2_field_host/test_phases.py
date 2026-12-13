"""No Linux actions, private input, service or socket."""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import phases as p

T = "a" * 32
DB = "0100007F:4B6A"
TOOLS = {key: p.SHARED + val for key, val in p.TOOLS.items()}


class Checks(unittest.TestCase):
    def mock(self, obj, member, **args):
        ctx = patch.object(obj, member, **args)
        self.addCleanup(ctx.stop)
        return ctx.start()

    def setUp(self):
        self.commands = self.mock(p.o, "command")
        self.mock(p.o.PROBE, "manager", return_value="")
        self.mock(p.o.PROBE, "absent", return_value=True)
        self.mock(p.time, "sleep")
        self.mock(p.os, "pidfd_open", create=True, return_value=101)
        self.mock(p.os, "close")
        self.mock(p.signal, "SIGUSR1", create=True, new=10)
        self.signal = self.mock(p.signal, "pidfd_send_signal", create=True)
        self.db, self.app = Mock(), Mock()
        self.db.pid = 194
        self.db.output.return_value = p.DB_READY
        self.db.running.return_value = {DB}
        self.app.state.side_effect = ["running", "exited"]
        self.db.state.return_value = "exited"

    def test_contract(self):
        for path, pin in p.WORKLOAD.items():
            self.assertTrue(p.e.checked(path, pin))
        db, body = p.definition(T, "db", TOOLS["db"])
        name, app = p.definition(T, "app", TOOLS["app"])
        self.assertNotEqual(name, db)
        self.assertIn(("JoinsNamespaceOf=" + db).encode(), app)
        self.assertIn(b"User=atsd", body)
        self.assertIn(b"User=atsa", app)
        self.assertNotIn(b"mysql-run", app)
        self.assertNotIn(b"db-data", app)
        self.assertNotIn(b"app-data", body)
        self.assertNotIn(b"FixtureSockets", body)
        for data in (app, body):
            for key in (b"PrivateNetwork=yes", b"IPAddressDeny=any", b"127.0.0.1/32",
                        b"MemoryMax=1G", b"NoExecPaths=", b"RootDirectory=", b"MemorySwapMax=0"):
                self.assertIn(key, data)
            self.assertNotIn(b"[Install]", data)

    def test_reject_untrusted_bind(self):
        with self.assertRaises(ValueError):
            p.definition(T, "app", TOOLS["app"] + ("/etc",))

    def test_unknown_role(self):
        with self.assertRaises(ValueError):
            p.definition(T, "admin", TOOLS["db"])

    def test_missing_pins(self):
        with self.assertRaises(ValueError):
            p.runtime({})
        self.commands.assert_not_called()

    def test_stage_requires_known_static_unit_alone(self):
        write = self.mock(p.o, "write_new", return_value=(1, 2))
        for rows in ("basic.target static", "basic.target  static  -", "",
                     "basic.target disabled", "basic.target static -\ntrial.service static -"):
            def manager(action, *options):
                if action == "list-units":
                    return ""
                # Ubuntu 24.04 list-unit-files exits 1 on an empty match (WI035).
                if "basic.target" not in options:
                    raise RuntimeError("empty unit match")
                return rows
            role = Mock(pin=None, worker="trial.service")
            p.o.PROBE.manager.side_effect = manager
            write.reset_mock()
            if rows in ("basic.target static", "basic.target  static  -"):
                p.Role.stage(role)
                write.assert_called_once()
            else:
                with self.assertRaises(ValueError):
                    p.Role.stage(role)
                write.assert_not_called()

    def test_smoke(self):
        p.smoke(self.db, self.app, Mock())
        self.db.finish.assert_called_once()
        self.app.finish.assert_called_once()
        self.signal.assert_called_once_with(101, 10)

    def test_bad_ready(self):
        self.db.output.return_value = b"HOLD"
        with self.assertRaises(ValueError):
            p.smoke(self.db, self.app, Mock())
        self.app.start.assert_not_called()

    def test_missing_db(self):
        self.db.running.return_value = set()
        with self.assertRaises(ValueError):
            p.smoke(self.db, self.app, Mock())
        self.signal.assert_not_called()

    def test_app_failure(self):
        self.app.finish.side_effect = ValueError
        with self.assertRaises(ValueError):
            p.smoke(self.db, self.app, Mock())
        self.signal.assert_not_called()

    def test_no_reordered_release(self):
        rows = []
        for name, role in [("app", self.app), ("db", self.db)]:
            role.stop.side_effect = lambda n=name: rows.append("stop" + n)
            role.release.side_effect = lambda n=name: rows.append("drop" + n)
        p.cleanup([self.db, self.app])
        self.assertEqual(rows, ["stopapp", "stopdb", "dropapp", "dropdb"])

    def test_no_unwind_on_uncertainty(self):
        self.app.stop.side_effect = ValueError
        with self.assertRaises(ValueError):
            p.cleanup([self.db, self.app])
        self.db.release.assert_not_called()
        self.commands.assert_not_called()

    def launch(self):
        host = Mock(created=p.time.monotonic(), pending=False, group="synthetic.slice")
        self.host = host
        self.mock(p, "runtime", return_value=TOOLS)
        self.mock(p.c, "host_sample")
        self.mock(p.o, "empty_group", return_value=True)
        self.mock(p, "populate")
        self.mock(p, "Role", side_effect=[self.db, self.app])
        p.launch(host, Mock(), {})

    def test_late_failure_clean(self):
        self.app.finish.side_effect = ValueError
        with self.assertRaises(ValueError):
            self.launch()
        self.db.release.assert_called_once()
        self.app.release.assert_called_once()
        self.assertFalse(self.host.pending)

    def test_partial_stage(self):
        self.app.stage.side_effect = ValueError
        with self.assertRaises(ValueError):
            self.launch()
        self.db.stop.assert_called_once()
        self.app.stop.assert_not_called()
        self.db.start.assert_not_called()

    def test_no_parent_cleanup_when_unknown(self):
        self.db.stop.side_effect = ValueError
        with self.assertRaises(ValueError):
            self.launch()
        self.assertTrue(self.host.pending)
        self.db.release.assert_not_called()


if __name__ == "__main__":
    unittest.main()
