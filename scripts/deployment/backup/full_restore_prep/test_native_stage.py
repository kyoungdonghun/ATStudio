import ast
from pathlib import Path, PurePosixPath
import unittest
import native_stage


class NativeStageTests(unittest.TestCase):
    trial = "e10a"*8

    def test_unit_inventory_and_bind_scope(self):
        names = native_stage.identifiers(self.trial)
        base = PurePosixPath(native_stage.plan.ROOT) / self.trial
        tools = ["/usr/bin/mysql", "/usr/lib/python3.12"]
        units = native_stage.definitions(base, self.trial, tools)
        self.assertEqual(set(units), {names[k] for k in ("slice","db","app","probe")})
        for role in ("db","app","probe"):
            unit = units[names[role]]
            self.assertIn("User="+names[role+"user"]+"\n", unit)
            for directive in ("DynamicUser=yes","CapabilityBoundingSet=","RootDirectory="+str(base)+"/rootfs",
                              "PrivateNetwork=yes","ProtectSystem=strict","IPAddressDeny=any",
                              "Slice="+names["slice"],"RuntimeMaxSec=420"):
                self.assertIn(directive,unit.splitlines())
            self.assertNotIn("[Install]",unit)
            for line in unit.splitlines():
                if line.startswith(("BindReadOnlyPaths=","BindPaths=")):
                    source=line.split("=",1)[1].split(":",1)[0]
                    self.assertTrue(source in tools or source.startswith(str(base)+"/"),source)
        self.assertNotIn("seed-all.sql",units[names["app"]])
        self.assertNotIn("clone.properties",units[names["db"]])
        self.assertNotIn("clone.properties",units[names["probe"]])
        self.assertIn("CPUQuota=10%",units[names["probe"]])
        self.assertIn("MemoryMax=96M",units[names["probe"]])
        self.assertIn("MemoryMax=2G",units[names["slice"]])
        self.assertIn("ReadWritePaths=+/var/lib/mysql +/run/mysqld",units[names["db"]])

    def test_generated_units_do_not_use_persistent_state(self):
        for name,content in native_stage.definitions(Path("/isolated")/self.trial,self.trial,[]).items():
            for line in content.splitlines():
                self.assertFalse(line.startswith(("StateDirectory=", "CacheDirectory=", "LogsDirectory=",
                                                 "RuntimeDirectory=", "EnvironmentFile=", "WantedBy=")))
            if "[Service]" in content:
                role=name.split("-")[-1].removesuffix(".service")
                self.assertIn(f"/tmp-{role}:/tmp",content)
                self.assertIn(f"/vartmp-{role}:/var/tmp",content)
                self.assertIn(f"native_worker.py scratch-{role} {self.trial}",content)

    def test_rejects_invalid_ids_and_checks_packaged_files(self):
        for trial in ("", "../../atstudio", "a"*31, "a"*33, "a"*31+";"):
            with self.assertRaises(RuntimeError):
                native_stage.identifiers(trial)
        for name in native_stage.FILES:
            source = (Path(__file__).parent/name).read_text(encoding="utf-8")
            ast.parse(source)


if __name__ == "__main__":
    unittest.main()
