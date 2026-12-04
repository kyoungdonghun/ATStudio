"""Read-only Linux checks for two already-running synthetic rehearsal units."""
import argparse
import os
from pathlib import Path
import socket
import subprocess
import sys

from plan import ROOT, check, units


def main_pid(unit):
    value = subprocess.check_output(["/usr/bin/systemctl", "show", unit, "-p", "MainPID", "--value"],
                                    text=True, timeout=5).strip()
    check(value.isdecimal() and int(value) > 1, "unit inactive")
    return Path("/proc") / value


def mount_mode(rows, dest):
    hits = [r.split()[5].split(",") for r in rows if r.split()[4] == dest]
    check(len(hits) == 1, "missing or stacked lab mount")
    return hits[0]


def listener_addresses(rows):
    return {(socket.inet_ntoa(bytes.fromhex(row.split()[1][:8])[::-1]),
             int(row.split()[1].split(":")[1], 16))
            for row in rows[1:] if row.split()[3] == "0A"}


def status_of(proc):
    return dict(line.split(":", 1) for line in (proc / "status").read_text().splitlines() if ":" in line)


def incarnation(unit):
    proc = main_pid(unit)
    start = (proc / "stat").read_text().rsplit(")", 1)[1].split()[19]
    return proc, start


def inspect(trial):
    definitions = units(trial)
    check(sys.platform == "linux", "native Linux probe required")
    dbunit, appunit = [u for u in definitions if u.endswith(".service")]
    source_units = ("atstudio.service", "atstudio-db.service")
    instances = {name: incarnation(name) for name in (dbunit, appunit, *source_units)}
    db, app = (instances[name][0] for name in (dbunit, appunit))
    sources = [instances[name][0] for name in source_units]
    base = Path(ROOT) / trial
    check(list(base.resolve().parents)[0] == Path(ROOT) and not base.is_symlink(), "unexpected lab target")
    net = os.readlink(app / "ns/net")
    check(net == os.readlink(db / "ns/net")
          and net not in {os.readlink(p / "ns/net") for p in [*sources, Path("/proc/1")]},
          "network namespace mismatch")
    check(listener_addresses((app / "net/tcp").read_text().splitlines())
          == {("127.0.0.1", 19306), ("127.0.0.1", 19480)}, "unexpected clone listeners")
    tcp6 = app / "net/tcp6"
    check(not tcp6.exists() or all(r.split()[3] != "0A" for r in tcp6.read_text().splitlines()[1:]),
          "unexpected IPv6 listener")
    check(len((app / "net/dev").read_text().splitlines()) == 3
          and (app / "net/dev").read_text().splitlines()[-1].split(":")[0].strip() == "lo",
          "non-loopback interface")
    binds = {dbunit: {"/lab/mysql": ("mysql", "rw")},
             appunit: {"/lab/app.jar": ("serving/app.jar", "ro"),
                       "/lab/public": ("serving/public", "ro"),
                       "/lab/private": ("serving/private", "ro"),
                       "/lab/clone.properties": ("clone.properties", "ro")}}
    effective_uids = set()
    for proc, unit in ((db, dbunit), (app, appunit)):
        status = status_of(proc)
        check(all(int(uid) > 0 for uid in status["Uid"].split()) and int(status["CapEff"], 16) == 0
              and int(status["CapBnd"], 16) == 0 and int(status["NoNewPrivs"]) == 1, "privilege drift")
        effective_uids.add(int(status["Uid"].split()[1]))
        root = proc / "root"
        check(root.samefile(base / "rootfs"), "wrong rootfs")
        group = (proc / "cgroup").read_text().strip()
        check(group == f"0::/atsrestore{trial}.slice/{unit}", "wrong cgroup")
        mounts = (proc / "mountinfo").read_text().splitlines()
        for dest, (source, mode) in binds[unit].items():
            check((root / dest[1:]).samefile(base / source) and mode in mount_mode(mounts, dest),
                  "incorrect lab mount")
        blocked = ["srv/atstudio", "opt/atstudio", "etc/atstudio", "var/lib/atstudio", "var/lib/atstudio-backup",
                   "var/lib/atstudio-online-trial", "run/mysqld/mysqld.sock",
                   "run/dbus/system_bus_socket", "run/docker.sock", "root/.ssh", "root/.aws",
                   "lab/mysql" if unit == appunit else "lab/clone.properties"]
        for path in blocked:
            item = root / path
            # Blank mountpoints may be shipped in the clean OS image.
            check(not os.path.lexists(item) or (not item.is_symlink() and item.is_dir() and not any(item.iterdir())),
                  "unexpected host or other role material")
    source_uids = {int(uid) for proc in sources for uid in status_of(proc)["Uid"].split()}
    check(len(effective_uids) == 2 and not effective_uids & source_uids, "identity reused")
    for unit, original in instances.items():
        check(incarnation(unit) == original, "source or clone process changed")
    print("Checked lab process identities, namespaces, mounts, capabilities and listeners.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("trial")
    inspect(cli.parse_args().trial)
