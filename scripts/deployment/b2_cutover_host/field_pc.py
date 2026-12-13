"""WI074. Fixed WI073 package and authenticated WI071 witness transport. No CLI."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time

HERE=Path(__file__).resolve().parent
RECEIVER="a5034b2ac740011bca20dda861c0cdf1fc1a564e33d6fc2cd36a4dd33d923b9c"
RECEIVER_SIZE=13637
# Keep the audited command below the Windows SSH argument limit. Only the
# fixed receiver may be imported. Its bytes precede the manifest on one pipe.
BOOTSTRAP="""import hashlib,importlib.abc,importlib.util,sys
source=sys.stdin.buffer.read(13637)
if len(source)!=13637 or hashlib.sha256(source).hexdigest()!="a5034b2ac740011bca20dda861c0cdf1fc1a564e33d6fc2cd36a4dd33d923b9c":
    sys.exit(77)
class Receiver(importlib.abc.SourceLoader):
    def get_filename(self,name):
        if name!="field_receiver":
            raise ImportError
        return "field_receiver.py"
    def get_data(self,path):
        if path!="field_receiver.py":
            raise OSError
        return source
spec=importlib.util.spec_from_loader("field_receiver",Receiver())
module=importlib.util.module_from_spec(spec)
sys.modules["field_receiver"]=module
spec.loader.exec_module(module)
try:
    module.start(sys.argv[1:])
except BaseException:
    sys.exit(78)
"""
LOCAL={
    "b2_cutover_host/point_link_pc.py":"8c478a947bee2e1302b8983b09031f7b2ba397bb3b22d95878e74056871d5c3a",
    "b2_cutover_host/point_owner_pc.py":"29d372ff8e3fb78bb6e3f2e2bca102624d45c5f0ae0b79ab739d76dc7603b5fd",
    "b2_history/witness_windows.py":"3b5e0b65b02b0f49fb6207b99bb2eaa1bdd9937b3a742013e9894294c8a21bb0",
    "b2_history/witness_acl.ps1":"7a7c42dcdae861d52288047365ba7b815bf113281bc14e083f2a2c93381650cd",
    "backup/private-custody.ps1":"48c13c38d1eda6a05b5be5940c9c9cff714a1b38f8571610559a54c5662f7778",
}
OPERATOR="e476c567da9c335121f86a28f3641942b933394d1e20871c0ed34d88b63a2d1f"
JAVA="83e35e005dae263e9fa65c2da3be0ef673fe5fc416e16b16092ac86c70aecd8b"
KEY_CLASS="4c1472bcc9a30bdb5800f9cde61edc33517dfe35f5ac55f93166a5ebfde4909e"
EVENTS=set(("start source service roster media mirror prior verified accepted ready-mid ready-b2 ready-replay "
            "prepared stopped migrated b1-recovered admitted captured bound replay-claim replayed witnessed active").split())
_LOCK=threading.Lock()
_APPROVED=None
_CONSUMED=False


def _pinned(path,expected):
    if path.resolve(strict=True)!=path or not path.is_file():
        raise RuntimeError("WI074_LOCAL_FILE")
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise RuntimeError("WI074_LOCAL_PIN")
    return raw


def _receiver():
    path=HERE/"field_receiver.py"
    _pinned(path,RECEIVER)
    spec=importlib.util.spec_from_file_location("wi074_receiver",path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


r=_receiver()


def _prepare(pack):
    r.need(type(pack) is dict)
    entries=pack.copy()
    for name,value in r.PINS.items():
        if name.startswith("src/"):
            raw=_pinned(HERE.parent/name[4:],value)
            r.need(entries.setdefault(name,raw)==raw)
    r.need(set(entries)==set(r.PINS)|set(r.INPUTS) and all(type(b) is bytes for b in entries.values()))
    for name in r.INPUTS:
        r.fields(name,entries[name])
    raw=r.encoded({k:[len(v),r.digest(v)] for k,v in entries.items()})+b"\n"
    stamp=r.digest(raw)
    manifest=r.header(raw,stamp)
    for name,pin in json.loads(entries["policy.json"])["policy_pins"].items():
        r.need(pin==manifest["docs/"+name][1])
    return entries,raw,stamp


def _identity(ssh,env,witness):
    """Accept exactly the approved operator's no-forward SSH and WI062 enrollment."""
    r.need(os.name=="nt" and not sys.flags.optimize and type(ssh) is list and type(env) is dict
           and type(witness) is dict and set(witness)=={"public_der","enrollment","java","classes","key_root","receipts"})
    for key,value in LOCAL.items():
        _pinned(HERE.parent/key,value)
    _pinned(HERE.parents[1]/"validation/vps-selling-web/operator.py",OPERATOR)
    if str(HERE) not in sys.path:
        sys.path.insert(0,str(HERE))
    import point_link_pc as peer
    r.need(Path(peer.__file__)==HERE/"point_link_pc.py")
    args,trusted=peer.pc.w._protection.ssh()
    r.need(ssh==args and env==trusted)
    private=Path(os.environ["LOCALAPPDATA"])/"ATStudio"/"Private"/"b2-initial-20261213"
    java=Path(shutil.which("java")).resolve(strict=True)
    values=dict(key_root=private/"key",receipts=private/"receipts",java=java,classes=private/"classes")
    r.need(all(witness[k]==v for k,v in values.items()) and not values["receipts"].exists()
           and private.is_absolute() and private.resolve(strict=True)==private)
    _pinned(java,JAVA)
    _pinned(values["classes"]/"HistoryCrypto.class",r.PINS["classes/HistoryCrypto.class"])
    _pinned(values["classes"]/"WitnessKey.class",KEY_CLASS)
    en=witness["enrollment"]
    pub=witness["public_der"]
    r.need(type(en) in (list,tuple) and len(en)==2 and type(en[0]) is int and en[0]==-1
           and r.pin(en[1]) and type(pub) is bytes and re.fullmatch("302a300506032b6570032100[a-f0-9]{64}",pub.hex()))
    values.update(enrollment=tuple(en),public_der=pub)
    binding=r.digest(r.encoded([args,pub.hex(),tuple(en),str(private),str(java)]))
    return args,trusted,values,binding,peer


def _command(stamp,execute):
    r.need(r.pin(stamp) and type(execute) is bool)
    cmd=shlex.join(["sudo","-n","/usr/bin/setpriv","--no-new-privs","/usr/bin/python3",
                    "-I","-S","-B","-c",BOOTSTRAP,"execute" if execute else "verify",stamp])
    r.need(len(cmd)<2000)
    return cmd


def _events(pipe,events):
    while True:
        line=pipe.readline(1025)
        if not line:
            break
        match=re.fullmatch(rb"WI073\t\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+09:00\t([a-z0-9-]{1,40})\n",line)
        if match and len(events)<96:
            code=match[1].decode("ascii")
            if code in EVENTS or re.fullmatch("hold-[0-9]{1,5}-[0-9]{1,5}",code):
                events.append(code)
                print("WI073 "+code,flush=True,file=sys.stderr)


def _exchange(reader,writer,request,peer,witness,previous):
    entries,raw,stamp=request
    source=_pinned(HERE/"field_receiver.py",RECEIVER)
    r.need(len(source)==RECEIVER_SIZE and writer.write(source)==RECEIVER_SIZE and writer.write(raw)==len(raw))
    for name in sorted(entries):
        payload=entries[name]
        r.need(writer.write(payload)==len(payload))
    writer.flush()
    reply=r.decode(reader.readline(8193))
    if previous is None:
        r.need(type(reply) is list and len(reply)==4 and reply[:3]==[r.CODE,"done",stamp])
        return r.verified(reply[3]),dict(stage="verified",snapshots=15)
    r.need(type(reply) is list and len(reply)==5 and reply[:3]==[r.CODE,"compare",stamp]
           and r.pin(reply[3]) and r.verified(reply[4])==previous)
    r.send(writer,[r.CODE,"accept",stamp,reply[3],r.digest(r.encoded(previous))])
    approval=[]

    def allow_open(anchor,database):
        r.need(not approval and r.pin(anchor) and r.pin(database) and time.time()<previous["required_until"])
        approval.append((anchor,database))
        return True

    params={k:v for k,v in previous.items() if k!="stage"}
    local=peer.serve(reader=reader,writer=writer,allow_open=allow_open,**witness,**params)
    r.need(approval==[(local["receipt"],local["db"])] and type(local["epoch"]) is int and local["epoch"]==1
           and all(type(local[k]) is int and local[k]>0 for k in ("cipher_bytes","history_bytes","objects"))
           and local["cipher_bytes"]+local["history_bytes"]<=12_000_000_000)
    final=r.decode(reader.readline(8193))
    r.need(final==[r.CODE,"done",stamp,dict(stage="active",receipt=local["receipt"],epoch=1)]
           and type(final[-1]["epoch"]) is int)
    return None,dict(stage="active",epoch=1,objects=local["objects"],cipher_bytes=local["cipher_bytes"],
                     history_bytes=local["history_bytes"])


def _transport(request,identity,prior):
    args,env,witness,_,peer=identity
    command=_command(request[-1],prior is not None)
    events=[]
    with subprocess.Popen(args+[command],env=env,shell=False,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW) as proc:
        logs=threading.Thread(target=_events,args=(proc.stderr,events),daemon=True)
        deadline=threading.Timer(5800 if prior is not None else 760,proc.kill)
        deadline.daemon=True
        logs.start()
        deadline.start()
        try:
            result=_exchange(proc.stdout,proc.stdin,request,peer,witness,prior)
            proc.stdin.close()
            r.need(proc.stdout.read(1)==b"" and proc.wait(timeout=30)==0)
            logs.join(5)
            r.need(not logs.is_alive())
            return result
        finally:
            deadline.cancel()
            if proc.poll() is None:
                try:
                    proc.stdin.close()
                    proc.wait(timeout=30)
                except (OSError,subprocess.TimeoutExpired):
                    proc.kill()
                    proc.wait(timeout=10)


def run(pack,ssh,env,witness,*,execute=False):
    """Verify first. Execute once, in this same process, only on fresh matching re-admission."""
    global _APPROVED,_CONSUMED
    phase="PACKAGE"
    with _LOCK:
        try:
            r.need(type(execute) is bool and not _CONSUMED)
            request=_prepare(pack)
            phase="OPERATOR"
            identity=_identity(ssh,env,witness)
            binding=(os.getpid(),request[-1],identity[3])
            phase="ADMISSION"
            previous,_APPROVED=_APPROVED,None
            prior=None
            if execute:
                r.need(previous is not None and previous[0]==binding and 0<=time.monotonic()-previous[1]<=900)
                prior=r.verified(previous[2])
                _CONSUMED=True
            phase="RECONCILE" if execute else "PREFLIGHT"
            state,safe=_transport(request,identity,prior)
            if not execute:
                _APPROVED=(binding,time.monotonic(),state)
            return safe
        except BaseException:
            _APPROVED=None
            raise RuntimeError("WI074_"+phase+"_HOLD") from None
