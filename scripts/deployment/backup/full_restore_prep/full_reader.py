"""Root-owned, capability-free and IP-fenced entry for the exact historical reader."""
import errno
import os
from pathlib import Path
import re
import socket
import sys
import time


def run():
    trial=sys.argv[1]
    inv=os.environ.get("INVOCATION_ID","")
    if not re.fullmatch("[a-f0-9]{32}",trial) or not re.fullmatch("[a-f0-9]{32}",inv):
        raise ValueError("invalid trial invocation")
    fields=dict(line.split(":",1) for line in Path("/proc/self/status").read_text().splitlines() if ":" in line)
    if int(fields["CapEff"],16) or int(fields["CapBnd"],16) or int(fields["NoNewPrivs"])!=1:
        raise ValueError("reader capabilities")
    group="atsrestore"+trial
    if Path("/proc/self/cgroup").read_text().strip()!="0::/"+group+".slice/"+group+"-reader.service":
        raise ValueError("reader cgroup")
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as blocked:
            blocked.sendto(b"",("127.0.0.1",443))
    except OSError as exc:
        if exc.errno not in (errno.EACCES,errno.EPERM):raise ValueError("unknown network denial") from None
    else:raise ValueError("missing network restriction")
    for path in ("/etc/atstudio","/srv/atstudio","/opt/atstudio","/var/lib/mysql","/var/lib/atstudio-backup",
                 "/run/dbus/system_bus_socket","/run/mysqld/mysqld.sock","/root/.ssh"):
        if os.path.lexists(path):raise ValueError("reader host exposure")
    gate=Path("/operator")/(inv+".ok")
    for _ in range(200):
        if gate.is_file() and gate.read_text()==trial:break
        time.sleep(.1)
    else:raise ValueError("native network attestation absent")
    os.execve(sys.executable,[sys.executable,"-I","-B","/lab/historical_intake.py","read",trial],
              {"PATH":"/usr/bin:/bin","HOME":"/tmp","LANG":"C.UTF-8","GOMAXPROCS":"1",
               "SSL_CERT_FILE":"/etc/ssl/certs/ca-certificates.crt","AWS_EC2_METADATA_DISABLED":"true"})


if __name__=="__main__":run()
