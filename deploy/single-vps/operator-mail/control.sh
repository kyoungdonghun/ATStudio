#!/bin/sh
set -eu
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
umask 077
base=/opt/atstudio/operator-mail
etc=/etc/atstudio-operator-mail
unit=atstudio-operator-mail.service
state=/var/lib/atstudio-operator-mail
case "$1" in
install)
    test ! -e "$base" && test ! -e "$etc" && test ! -e "/etc/systemd/system/$unit"
    test -z "$(ss -H -ltn 'sport = :19437')"
    test -s /etc/credstore.encrypted/atstudio-restricted-mail/provider.json.cred
    printf '%s  %s\n' 0636bac94982d18d39e64f602eb4435e3dc45e319ba66bea7ee4a5f498916ae1 /opt/atstudio/restricted-mail/app.jar | sha256sum -c --status
    work=$(mktemp -d)
    trap 'rm -f -- "$work/bundle"; rmdir -- "$work"' EXIT
    head -c 262145 > "$work/bundle"
    test "$(stat -c %s "$work/bundle")" -lt 262145
    printf '%s  %s\n' "$2" "$work/bundle" | sha256sum -c --status
    python3 - "$work/bundle" "$base" "$etc" <<'PY'
import hashlib, os, re, sys, secrets
from pathlib import Path
from zipfile import ZipFile
z=ZipFile(sys.argv[1]);base,etc=map(Path,sys.argv[2:])
expected={"relay.py","operator_mail.py","atstudio-operator-mail.service","classes/SalesMailSubmit.class","classes/SensTrialSubmit.class","classes/OperationalMailSubmit.class","namespace/routing-pins/contact.sha256","namespace/routing-pins/service.sha256","contact"}
assert set(z.namelist())==expected and len(z.infolist())==len(expected) and sum(x.file_size for x in z.infolist())<262145
target=z.read("contact")
assert re.fullmatch(b"[A-Za-z0-9._%+-]{1,64}@gmail[.]com",target)
assert hashlib.sha256(target).hexdigest()==z.read("namespace/routing-pins/contact.sha256").decode().strip()
base.mkdir(mode=0o755);base.chmod(0o755)
etc.mkdir(mode=0o700)
for name in sorted(expected-{"contact"}):
 p=base/name
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_bytes(z.read(name));p.chmod(0o444)
for name in ("namespace","namespace/routing-pins","classes"):
 (base/name).chmod(0o755)
(etc/"smtp-auth").write_text(secrets.token_urlsafe(32))
(etc/"contact").write_bytes(target)
PY
    ln -s /opt/atstudio/restricted-mail/app.jar "$base/app.jar"
    install -m 0644 "$base/$unit" "/etc/systemd/system/$unit"
    systemctl daemon-reload
    systemctl enable --now "$unit" >/dev/null
    n=0
    until test -n "$(ss -H -ltn 'sport = :19437')"; do test "$n" -lt 20; n=$((n+1)); sleep 1; done
    echo OPERATOR_SERVICE_ENABLED
    ;;
status)
    systemctl is-enabled "$unit"
    systemctl is-active "$unit"
    python3 - "$state/sales.sqlite" <<'PY'
import sqlite3,sys
from pathlib import Path
db=sqlite3.connect(Path(sys.argv[1]).as_uri()+"?mode=ro",uri=True)
for kind in (22,26):
 for status in ("attempting","accepted","unknown"):
  print("kind"+str(kind)+"_"+status+"="+str(db.execute("select count(*) from requests where kind=? and status=?",(kind,status)).fetchone()[0]))
PY
    ;;
probe)
    systemctl is-active --quiet "$unit"
    python3 - "$state/sales.sqlite" <<'PY'
import hashlib,sqlite3,sys
from pathlib import Path
db=sqlite3.connect(Path(sys.argv[1]).as_uri()+"?mode=ro",uri=True)
key=hashlib.sha256(b"WI007/operator-connectivity/v1").hexdigest()
fp=hashlib.sha256(("billing|"+key).encode()).hexdigest()
assert not db.execute("select 1 from requests where fingerprint=?",(fp,)).fetchone()
PY
    exec python3 -I -B "$base/operator_mail.py" probe
    ;;
*) exit 2 ;;
esac
