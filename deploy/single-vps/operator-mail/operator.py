"""Provision the persistent, scoped operator relay and submit its single approved test."""
import base64
import importlib.util
import io
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZipInfo

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
opfile=ROOT/"scripts/validation/vps-selling-web/operator.py"
spec=importlib.util.spec_from_file_location("op",opfile)
op=importlib.util.module_from_spec(spec)
spec.loader.exec_module(op)


def bundle():
    out=io.BytesIO()
    classes=["SalesMailSubmit","SensTrialSubmit","OperationalMailSubmit"]
    with tempfile.TemporaryDirectory() as tmp:
        sources=[ROOT/"scripts/validation/feature-trial"/(c+".java") for c in classes[:2]]+[HERE/(classes[2]+".java")]
        subprocess.run(["javac","--release","17","-encoding","UTF-8","-d",tmp]+list(map(str,sources)),check=True)
        files={"classes/"+c+".class":(Path(tmp)/(c+".class")).read_bytes() for c in classes}
    for name in ("operator_mail.py","atstudio-operator-mail.service"):
        files[name]=(HERE/name).read_bytes().replace(b"\r\n",b"\n")
    files["relay.py"]=(HERE.parent/"restricted-mail/relay.py").read_bytes().replace(b"\r\n",b"\n")
    recipient = op.PRIVATE / "wi007-admin-mail/contact.dpapi"
    if not recipient.exists():
        # Enroll the already-confirmed administrator from the preceding protected approval.
        enrolled = (op.PRIVATE / "wi006-sale-vps/contact.dpapi").read_bytes()
        op.check_pin("contact", op.dpapi(enrolled, True))
        op.write_new(recipient, enrolled)
    files["contact"]=op.dpapi(recipient.read_bytes(),True)
    op.check_pin("contact",files["contact"])
    for role in ("service","contact"):
        files["namespace/routing-pins/"+role+".sha256"]=(op.PINS/(role+".sha256")).read_bytes()
    with ZipFile(out,"w") as z:
        for name,data in sorted(files.items()):
            z.writestr(ZipInfo(name,(2026,12,3,0,0,0)),data)
    return out.getvalue()


def main(action):
    state=op.PRIVATE/"wi007-admin-mail"
    if not (state/"agent-socket").exists():
        op.write_new(state/"agent-socket",(op.STATE/"agent-socket").read_bytes())
    op.STATE=state
    args,env=op.ssh()
    args=args[:-1]+["-S",(state/"op.sock").as_posix(),args[-1]]
    op.require(action in ("install","status","probe"),"Unsupported action")
    payload=bundle() if action=="install" else b""
    extra=" "+op.sha(payload) if action=="install" else ""
    control=(HERE/"control.sh").read_bytes().replace(b"\r\n",b"\n")
    cmd='sudo -n /bin/sh -c "$(printf %s '+base64.b64encode(control).decode()+' | base64 -d)" wi007 '+action+extra
    r=subprocess.run(args+[cmd],env=env,input=payload,capture_output=True,timeout=70)
    for line in r.stdout.decode("ascii","replace").splitlines():
        if re.fullmatch(r"(enabled|active|inactive|failed|OPERATOR_[A-Z_]+|kind(22|26)_(attempting|accepted|unknown)=[0-9]+)",line):
            print(line)
    if r.returncode:
        print("Operator mail operation stopped; inspect state before retry")
    sys.exit(r.returncode)


if __name__=="__main__":
    main(sys.argv[1])
