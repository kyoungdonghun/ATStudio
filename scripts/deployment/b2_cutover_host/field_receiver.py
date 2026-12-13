"""WI074. Fixed root owner for one approved WI073 package. No selectable entry point."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import stat
import sys
import tempfile
import time

PINS = {
    "src/b2_cutover_host/database.py":"4415de0ed0916dc4116de8b66d91b2342b9dcf0c5dd6c9ddc9449d4a0daf9724",
    "src/b2_cutover_host/services.py":"7c52c1067c7de2d624b4837a2cf43a0d7157ea54ff715ee52df24068950268ba",
    "src/b2_cutover_host/services_linux.py":"ae9bf00e75b7f9b1482b2e4db12c3442e3ea4dc9d99d4e18d70c11df5b9cd170",
    "src/b2_cutover_host/services_render.py":"67c71aac1af2d6c2a6d95e0377ed4d52792da1c8fb1eaac32193757f5f04df38",
    "src/b2_cutover_host/point_owner.py":"13e106de143a73537245ec07c817dac728ee62e36716a368e403c7fdbf971239",
    "src/b2_cutover_host/point_link.py":"126272fd11b034fce6d55de9405cbea5c0dd0e92ccde3b51544d2729da542e2f",
    "src/b2_cutover_host/cutover.py":"9e6dfdf016428a6d9d28c19c1d57613427f5fc84decd904cc62abcfbbf5302f2",
    "src/b2_cutover_host/field_service.py":"5f861aa46a77012aaac922037faa8eed53e9285f8a0586e2ee71133ed46df3a0",
    "src/b2_cutover_host/field_host.py":"f885b016bfb37b6575c4bf6c3122ca102ab1be4e1b332b2ff8d566c3f40a8ca1",
    "src/b2_release_check/credential_host.py":"b99a173b13243a384dd31d8c568112e74ddfd6e4010de0b62058a5dbbcc908fb",
    "src/b2_initial_db/point.py":"22e06b2a863b8f6ed4bc88f8f7a7c42189f5ed10d50819da59e19ac2b31aa61b",
    "src/b2_initial_db/operator/entry.py":"5ea5590310a498ca48d4983f5f7d76bc9f76065b91a4a98ba105c5a45c727f6e",
    "src/b2_data_transition/guard.py":"59715c771d311c805d6df9ec8c2ce01d5f3b8de25a05a37bed0148bd6e1153b3",
    "src/b2_data_transition/relay.py":"039155d8b2c54304eaf4b271a44d88b35da94ab341ff255236a1d1b079293a5e",
    "src/b2_data_transition/shadow.py":"e09342ff02080155461736f35bde75401395dac9df9fef5599a13669f2565ed5",
    "src/b2_initial/local_058.py":"81e165adb0d2e9a6cc263480e3e50443d6f106e3c5ac759665f001acd7b72d2d",
    "src/b2_initial/store_058.py":"5e5cf5701ba1c88689e9a356136c22ad29915d13df1fe62ae735882c39f72c1c",
    "src/b2_initial/payload_058.py":"eaf743e9f1fcaaa7de93921a31ea48bbb7cf6198efc84defd40a0f30af38a6ef",
    "src/b2_history/history.py":"8a5a2048422fa434a950025ddb59a9ffd7f626f97d0b522df28f8531a2c998e5",
    "src/b2_history/iwinv.py":"4865d3005193bdb9033874c9c613bac242465c36d977509261a077fb411a62dd",
    "src/b2_history/derive.py":"d57fc576b6ff38a594d36bbb98ac74157a3c83b9863f7b5e74ad2bb36d530384",
    "src/backup/b2_native/b2_observe.py":"61959297f74d0e8adc317d11e86e7b058927ce32b7728f15346940eda527eaaa",
    "src/backup/backup_protocol.py":"4e7990ba8232f7871d9c3890149c63cd8611b0593e1ec60bf6a9255fd1eaa807",
    "src/backup/online_capture.py":"25f9d91140bb4a135167f12a142f94b67a2149a4a020d165447ac37d5b085146",
    "src/backup/outer_recovery.py":"3c070cd1c52b6b4f86e14e4bff72cc4ff25211b2d16875b485e943c84a6b4b31",
    "src/backup/online_restore.py":"f47ac0097877504bea0edf2fd74d9d0539127c4d970067f4cf5b82fb78fa4f9d",
    "src/backup/backup_runtime.py":"d00a68da416547051a5c87d0c5085550706f05762c9efc764ebaf13ec2c097eb",
    "src/backup/scheduled_dispatch.py":"50cd2cdc20c2184f7d2db3e77fc43bab4ec28d7854102c0aa0e44cc20283b8e8",
    "src/backup/live_service_capture.py":"c27496b4f0c433519962894eda9abb1a477f438e084d0d49b35efd2fe9cf6e34",
    "src/backup/pilot_capture_inputs.py":"469c90fcb0306ae345d420b2cac979da908a1d1e8eceb7384ec6d483d7a0233d",
    "src/backup/guarded_backup.py":"996bbd5903955adcdcf14133bf27b1659b5887c3b36b7803fae94e6bb98f9247",
    "src/backup/online_scheduled_dispatch.py":"83cab17c460d402de115a43ad4e31b4f2abb992e43c9827ea193afb9ca499f5a",
    "src/backup/host_adapter.py":"30854ee767f9fa2a8bead59b9f8efaba794b35a2617523518484ba2a6b330d2d",
    "builder/launch_052.py":"fcdb399f9122c8e6bb70850285a61fd73ddc6517e0d249237c0e021aef93a95e",
    "builder/atstudio-b2-056.service.in":"8140266fa820b2d7f7a36cd456758b303320c8225400600c4e06477e0584a255",
    "builder/storage_056.py.in":"8aeb38013ce23d3646b473772bd58a0fcdf922a9ae39357091fad6a1c4a28f32",
    "builder/build_056.py":"5763a02bf8b40c3f5a0cdf596bf415a598a7ef286e6f9035fa77d761b63b67ef",
    "bundle/runtime.py":"dd987f3f4acbe15b6dc8e2dd0d292a86a7789fb395cee6f63852f4a7d7fe50e0",
    "bundle/policy_046.py":"7f426ffe94578bda9c28c5037c1feb08adbefff692b3790271701a2cdbf7f562",
    "bundle/release.zip":"648bf06c3772ddadad7354595b8591d28dfee39c847bacebe43cd33dca0b70a0",
    "bundle/mail.zip":"d89b841b6dd8d5af96f17b3636835ad2c11007f8942702a5108107399aed77f3",
    "bundle/render_with_policy_v2.py":"9b305894340397fb970aaa9dbfc5be118a0807b6a8a1b5ba222d20ddb5a5464a",
    "ddl/original.sql":"60f3e427a26a56aa155437f141d92cb440b5255edfb6483a615fccd80261acd4",
    "ddl/manual-wi007-billing-mail.sql":"81effb9b0a89dff8b030f59d2bc5e863ee7038233b3222bb2e4b68adbd00384f",
    "ddl/manual-wi20261203-001-subscription-pricing.sql":"7801d2e3d20d11bc77a733e946eeb5af11cba1d0c8a1357d0cb5353336174eef",
    "ddl/manual-wi20261203-002-mail-campaigns.sql":"b42c3e1f6357841a9d7c4da1681a1e1eb7db1308536b8cf8afccbd5d8d0779d1",
    "ddl/manual-wi20261203-003-operational-mail.sql":"e7460ad537e07f7210291254b836492789ef4442503f50ccbed11131c0353792",
    "ddl/manual-wi20261212-011-b2-trial.sql":"8058db7b43f0e5f2003aadea116bcbdf286d2bfbd56623c7c96b8b529ffbdd72",
    "helper.jar":"421bc509c386ac136a1072d6915d73548c8569c371a1ec4edff52c8653ed24f2",
    "classes/HistoryCrypto.class":"5d07a4689b4b76bb90f4557d6295fd2b9e36d8cb0e272ad073b8a0d8398114c9",
}
INPUTS = {"roster.json":4096,"policy.json":2*1024**2,"docs/privacy.html":1024**2,"docs/terms.html":1024**2}
PROJECT = ("b2_cutover_host","b2_release_check","b2_data_transition","b2_initial_db",
           "b2_initial_db/operator","b2_initial","b2_history","backup","backup/b2_native")
CODE = "WI074/1"
MAX = 96*1024**2
REQUEST = {"consent","manifest","policy_pins","policy_sha256","contact","contact_sha256","service_sha256","toss_pins"}
AUTH = None
CONFIRMED = False


class Hold(Exception):
    pass


def need(ok):
    if not ok:
        raise Hold("WI074_HOLD")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(k):
    return type(k) is str and re.fullmatch("[a-f0-9]{64}",k)


def encoded(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def unique(pairs):
    need(len(pairs)==len(dict(pairs)))
    return dict(pairs)


def decode(line):
    value=json.loads(line,object_pairs_hook=unique)
    need(encoded(value)+b"\n"==line)
    return value


def fields(name,data):
    need(type(data) is bytes and 0<len(data)<=INPUTS[name])
    if name.startswith("docs/"):
        need(b"\x00" not in data and "2026-12-13" in data.decode("utf8"))
        return
    obj=json.loads(data,object_pairs_hook=unique)
    if name=="roster.json":
        need(type(obj) is list and len(obj)==30 and all(pin(k) for k in obj) and obj==sorted(set(obj)))
        return
    need(type(obj) is dict and set(obj)==REQUEST and set(obj["policy_pins"])=={"privacy.html","terms.html"}
         and set(obj["toss_pins"])=={"TOSS_CLIENT_KEY","TOSS_SECRET_KEY"}
         and all(pin(v) for v in [obj["contact_sha256"],obj["policy_sha256"],obj["service_sha256"],
                                   *obj["policy_pins"].values(),*obj["toss_pins"].values()])
         and digest(obj["contact"].encode())==obj["contact_sha256"]
         and obj["manifest"]["effective"]=="2026-12-13")


def header(raw,approved):
    need(type(raw) is bytes and 0<len(raw)<=65536 and digest(raw)==approved)
    entries=decode(raw)
    need(type(entries) is dict and set(entries)==set(PINS)|set(INPUTS))
    total=0
    for k,v in entries.items():
        need(type(v) is list and len(v)==2 and type(v[0]) is int and v[0]>0 and pin(v[1]))
        need(v[1]==PINS[k] if k in PINS else v[0]<=INPUTS[k])
        total+=v[0]
    need(total<=MAX)
    return entries


def stage(stream,root,approved):
    entries=header(stream.readline(65537),approved)
    for name,(size,expected) in sorted(entries.items()):
        target=root/name
        target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        need(target.parent.resolve(strict=True)==target.parent and target.is_relative_to(root))
        body_hash=hashlib.sha256()
        with target.open("xb") as output:
            while size:
                part=stream.read(min(1024**2,size))
                need(part and output.write(part)==len(part))
                body_hash.update(part)
                size-=len(part)
            output.flush()
            os.fsync(output.fileno())
        need(body_hash.hexdigest()==expected)
        if name in INPUTS:
            fields(name,target.read_bytes())
    for name,(size,expected) in entries.items():
        f=root/name
        meta=f.lstat()
        need(stat.S_ISREG(meta.st_mode) and meta.st_nlink==1 and meta.st_size==size and f.resolve()==f)
        with f.open("rb") as src:
            h=hashlib.sha256()
            for block in iter(lambda:src.read(1024**2),b""):
                h.update(block)
            need(h.hexdigest()==expected)
    cfg=json.loads((root/"policy.json").read_bytes())
    for name,pin_value in cfg["policy_pins"].items():
        need(entries["docs/"+name][1]==pin_value)


def verified(result):
    need(type(result) is dict and set(result)=={"stage","prior","repository","required_until","expiry"}
         and result["stage"]=="verified" and type(result["expiry"]) is type(result["required_until"]) is int
         and result["expiry"]==4102444799 and result["required_until"]==1799852400
         and time.time()<result["required_until"] and re.fullmatch(
             r"s3:https://kridc\.object\.iwinv\.kr/[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]",result["repository"]))
    prior=result["prior"]
    need(type(prior) is dict and set(prior)=={"listing","repository","snapshots"} and pin(prior["listing"])
         and pin(prior["repository"]) and type(prior["snapshots"]) is list and len(prior["snapshots"])==15
         and all(pin(v) for v in prior["snapshots"]) and sorted(set(prior["snapshots"]))==prior["snapshots"])
    return result


class Input:
    """Hold only the verified initial WI071 frame until its fixed peer consumes it."""
    def __init__(self,raw):
        self.raw=raw
        self.buffer=self
        self.first=None

    def readline(self,limit):
        if self.first is not None:
            line,self.first=self.first,None
            need(len(line)<=limit)
            return line
        return self.raw.readline(limit)


def send(writer,data):
    raw=encoded(data)+b"\n"
    need(len(raw)<=8192 and writer.write(raw)==len(raw))
    writer.flush()


def confirm(result):
    global CONFIRMED
    need(AUTH is not None and not CONFIRMED and isinstance(sys.stdin,Input))
    nonce=secrets.token_hex(32)
    send(sys.stdout.buffer,[CODE,"compare",AUTH,nonce,verified(result)])
    answer=decode(sys.stdin.buffer.readline(1025))
    need(answer==[CODE,"accept",AUTH,nonce,digest(encoded(result))])
    raw=sys.stdin.buffer.readline(2049)
    first=decode(raw)
    import point_link
    commitment=point_link.plan(result["repository"],result["prior"],result["expiry"],result["required_until"])
    need(type(first) is list and len(first)==4 and first[0]=="WI071/1" and pin(first[1])
         and first[2]==commitment and re.fullmatch("302a300506032b6570032100[a-f0-9]{64}",first[3]))
    sys.stdin.first=raw
    CONFIRMED=True
    return True


def start(args):
    import resource
    global AUTH
    need(sys.platform=="linux" and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
         and not sys.flags.optimize and os.getuid()==os.geteuid()==0 and len(args)==2
         and args[0] in ("verify","execute") and pin(args[1]) and b"NoNewPrivs:\t1\n" in Path("/proc/self/status").read_bytes())
    execute=args[0]=="execute"
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    os.umask(0o077)
    def timeout(sig,frame):
        raise Hold("WI074_TIMEOUT")
    signal.signal(signal.SIGALRM,timeout)
    signal.alarm(5600 if execute else 720)
    for name in ("/","/var","/var/lib"):
        info=Path(name).lstat()
        need(stat.S_ISDIR(info.st_mode) and info.st_uid==0 and not info.st_mode&0o022)
    root=Path(tempfile.mkdtemp(prefix="atstudio-wi074-",dir="/var/lib"))
    owner=root.lstat()
    try:
        need(owner.st_uid==0 and stat.S_IMODE(owner.st_mode)==0o700)
        stage(sys.stdin.buffer,root,args[1])
        sys.path[:0]=[str(root/"src"/d) for d in PROJECT]
        sys.modules["field_receiver"]=sys.modules[__name__]
        sys.stdin=Input(sys.stdin.buffer)
        if execute:
            AUTH=args[1]
        import field_host
        need(Path(field_host.__file__)==root/"src/b2_cutover_host/field_host.py")
        outcome=field_host.main(root,execute)
        if execute:
            need(CONFIRMED and sys.stdin.first is None and type(outcome) is dict
                 and set(outcome)=={"stage","receipt","epoch"} and outcome["stage"]=="active"
                 and pin(outcome["receipt"]) and type(outcome["epoch"]) is int and outcome["epoch"]==1)
        else:
            need(not CONFIRMED)
            verified(outcome)
    finally:
        signal.alarm(0)
        need(root.parent==Path("/var/lib") and root.name.startswith("atstudio-wi074-")
             and root.resolve(strict=True)==root and os.path.samestat(root.lstat(),owner)
             and shutil.rmtree.avoids_symlink_attacks)
        shutil.rmtree(root)
    send(sys.stdout.buffer,[CODE,"done",args[1],outcome])


if __name__=="__main__":
    try:
        start(sys.argv[1:])
    except BaseException:
        sys.exit(78)
