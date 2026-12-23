"""WI025. Explicit read-only compatibility check for two pinned local pricing JARs."""
import os
import secrets
import sys
import time
from unittest.mock import patch

import sales_replacement as drill
from sales_replacement import app, need, p, r

ARCHIVE = app.j.ROOT / "build/wi135-final" / drill.JAR.name
ARCHIVE_PIN = "6b8968b1b30ceab3e9501d18f397dbced2ff259a6967a0377d5b761310a36c0a"


def packages():
    # The release strings are identical. They do not identify the code.
    need(app.MODE == "JOURNEY " + drill.RELEASE and app.ARCHIVE_PIN == ARCHIVE_PIN
         and app.digest(ARCHIVE) == ARCHIVE_PIN and app.digest(drill.JAR) == drill.PIN
         and drill.PIN != ARCHIVE_PIN, "pricing package mismatch")


def sealed(sql):
    need(sql("""SELECT @@GLOBAL.super_read_only,@@GLOBAL.read_only,@@event_scheduler,
              (SELECT COUNT(*) FROM ats11b_sales.users
                 WHERE BINARY password='disabled' AND refresh_token IS NULL),
              (SELECT COUNT(*) FROM ats11b_sales.users)""") == "1\t1\tOFF\t3\t3", "fixture not sealed")


def run():
    need(__debug__ and os.name == "nt" and not app.j.listeners(), "idle Windows loopback required")
    packages()
    start = time.monotonic()
    deadline = start + 200
    with patch.object(p, "RELEASE", drill.RELEASE), r.isolated() as (sql, root, port):
        proof = r.setup(sql, root, "disabled")
        launch = p.transfer(sql, root, proof)
        code = drill.seed(sql, "disabled")
        dates = drill.license_dates(sql, code)
        original = drill.state(sql, root, proof["instance"], launch)
        media = (root/"public/tracks/audio/stream.mp3").read_bytes()
        need(drill.identity(sql, root, port) == proof["instance"], "fixture drift")
        key = secrets.token_hex(24)
        # Scope is the disposable child created above, terminated with both controls still ON.
        sql(f"""CREATE USER 'ats11b'@'127.0.0.1' IDENTIFIED BY '{key}';
            GRANT SELECT ON {p.TARGET}.* TO 'ats11b'@'127.0.0.1';
            GRANT SELECT ON {p.CONTROL}.launch TO 'ats11b'@'127.0.0.1';
            SET GLOBAL super_read_only=ON;""")
        fx = dict(PORT=port, USER="ats11b", PASSWORD=key, PUBLIC=root/"public",
                  PRIVATE=root/"private", RECEIPT=root/"receipt")

        def check():
            packages()
            sealed(sql)
            need(drill.identity(sql, root, port) == proof["instance"] and not app.j.listeners()
                 and drill.state(sql, root, proof["instance"], launch) == original
                 and drill.license_dates(sql, code) == dates, "read-only state changed")

        check()
        for label, path, pin in (("current", drill.JAR, drill.PIN), ("archive", ARCHIVE, ARCHIVE_PIN)):
            with app.launch(fx, root, path, label, deadline, pin) as proc:
                sealed(sql)
                drill.public(proc, deadline, media)
            check()
            print("read-only catalog and media, unchanged fixture", label, pin)
    need(not root.exists() and not app.j.listeners(), "cleanup incomplete")
    print("PASS CLEAN", "seconds", round(time.monotonic()-start, 3))


if __name__ == "__main__":
    need(len(sys.argv) == 1, "no operator arguments")
    run()
