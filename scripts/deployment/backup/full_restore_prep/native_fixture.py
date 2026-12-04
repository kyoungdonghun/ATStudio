"""Generate and test deterministic, noncustomer data for the WI003 Linux rehearsal."""
import argparse
import contextlib
import errno
import hashlib
from http.client import HTTPConnection
import io
import json
import os
from pathlib import Path
import re
import stat
import struct
import time
import wave
import zlib


CONTROL = b"ATS_FIXTURE_CONTROL\n"
TITLE = "Native restore fixture"
TAG = "Synthetic instrument"
ORIGINAL = "tracks/audio/native-original.wav"
STREAM = "tracks/audio/native-stream.wav"
COVER = "tracks/thumbnail/native-cover.png"
ATTACHMENT = "notices/attachments/native-note.txt"
PRIVATE_NOTE = b"SYNTHETIC PRIVATE ATTACHMENT\n"
CGROUP = Path("/sys/fs/cgroup")
HOST_LAB = Path("/var/lib/atstudio-restore-lab")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def trial_id(value):
    need(re.fullmatch("[a-f0-9]{32}",value), "invalid trial ID")
    return value


def wav(period):
    target = io.BytesIO()
    cycle = b"".join(struct.pack("<h", (3000 if k < period//2 else -3000)) for k in range(period))
    with wave.open(target,"wb") as stream:
        stream.setparams((1,2,8000,16000,"NONE","not compressed"))
        stream.writeframes((cycle*(16000//period+1))[:32000])
    return target.getvalue()


def thumbnail():
    def chunk(tag, data):
        return struct.pack(">I", len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data))
    return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",1,1,8,2,0,0,0))+
            chunk(b"IDAT",zlib.compress(b"\x00\x00\xff\x00"))+chunk(b"IEND",b""))


def seed():
    return f"""INSERT INTO users(id,email,nickname,role) VALUES(1,'native-fixture@example.invalid','Fixture Artist','ADMIN');
INSERT INTO tracks(id,title,bpm,tonality,user_id,audio_file,stream_audio_file,stream_required,is_active,thumbnail,duration)
VALUES(1,'{TITLE}',100,'D',1,'{ORIGINAL}','{STREAM}',1,1,'{COVER}',2),
      (2,'Unlisted fixture',90,'C',1,'{ORIGINAL}','{STREAM}',1,1,'{COVER}',2);
INSERT INTO tags(id,name,type) VALUES(1,'{TAG}','INSTRUMENT');
INSERT INTO track_tags(track_id,tag_id) VALUES(1,1);
INSERT INTO notices(id,user_id,title,content) VALUES(1,1,'Fixture notice','Fixture text');
INSERT INTO notice_attachments(id,notice_id,original_name,file_path,file_size)
VALUES(1,1,'native-note.txt','{ATTACHMENT}',{len(PRIVATE_NOTE)});
INSERT INTO site_settings(setting_key,setting_value) VALUES('listening.catalog.v1','{{"revision":1,"trackIds":[1]}}');
""".encode("ascii")


def build_inputs(base):
    """Only create named files in an exclusive operator-owned workspace; never overwrite."""
    base = Path(base)
    need(base.is_absolute() and base.is_dir() and base.resolve() == base, "unexpected fixture root")
    files = {
        "seed.sql": seed(),
        "host-only.canary": CONTROL,
        "serving/public/"+ORIGINAL: wav(32),
        "serving/public/"+STREAM: wav(16),
        "serving/public/"+COVER: thumbnail(),
        "serving/private/"+ATTACHMENT: PRIVATE_NOTE,
        "serving/public/ro-probe": CONTROL,
    }
    for name, body in files.items():
        target = base/name
        need(target.resolve() == target and not os.path.lexists(target), "fixture target collision")
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open("xb") as stream:
            stream.write(body)
        target.chmod(0o666 if name.endswith("/ro-probe") else 0o644)
    return {name: hashlib.sha256(body).hexdigest() for name,body in files.items()}


def require_invisible(path):
    try:
        path.lstat()
    except OSError as exc:
        need(exc.errno in (errno.ENOENT,errno.ENOTDIR,errno.EACCES,errno.EPERM),"unknown visibility error")
        return
    raise ValueError("foreign synthetic canary visible")


def access(role, trial):
    need(role in ("app","db") and os.geteuid() != 0, "fixture role privilege")
    need(Path("/lab/access-sentinel").read_bytes() == CONTROL, "own root control missing")
    require_invisible(HOST_LAB/trial_id(trial)/"host-only.canary")
    canary = Path("/lab/public/ro-probe")
    if role == "app":
        info = canary.stat()
        need(stat.S_ISREG(info.st_mode) and info.st_mode & 0o777 == 0o666 and canary.read_bytes()==CONTROL,
             "wrong read-only control")
        try:
            fd = os.open(canary, os.O_WRONLY|os.O_NOFOLLOW)
        except OSError as exc:
            need(exc.errno == errno.EROFS, "read-only mount did not enforce denial")
        else:
            os.close(fd)
            raise ValueError("app can write synthetic public mount")
        require_invisible(Path("/run/mysqld/clone-role.canary"))
    else:
        require_invisible(canary)
        # Verify writable mount only with a new marker. No production DB pathname is probed.
        db = Path("/var/lib/mysql")
        rows = [row.split() for row in Path("/proc/self/mountinfo").read_text().splitlines()]
        for endpoint in (str(db),"/run/mysqld"):
            mount = [r for r in rows if r[4]==endpoint]
            need(len(mount)==1 and "rw" in mount[0][5].split(",") and
                 mount[0][3] in ("/mysql","/mysql-run"),"synthetic DB mount not attested")
        require_invisible(Path("/lab/private")/ATTACHMENT)
        temporary = db/"ats-owned-create-probe"
        with temporary.open("xb") as target:
            target.write(CONTROL)
        need(temporary.read_bytes()==CONTROL,"datadir canary")
        temporary.unlink()
        with Path("/run/mysqld/clone-role.canary").open("xb") as target:
            target.write(CONTROL)
    return {"role":role,"access":"verified"}


def request(path, headers=None):
    with contextlib.closing(HTTPConnection("127.0.0.1",19480,timeout=5)) as conn:
        conn.request("GET",path,headers=headers or {})
        response = conn.getresponse()
        body = response.read(65537)
        need(len(body)<=65536,"oversized fixture HTTP response")
        return response.status, response.getheader("Content-Range"), body


def check_http():
    code,_,body = request("/api/tracks")
    need(code==200 and [item["id"] for item in json.loads(body)["dataList"]] == [1],"catalog")
    code,_,body = request("/api/tracks/1")
    need(code==200,"track response")
    track = json.loads(body)["data"]
    need(track["title"]==TITLE and track["artistName"]=="Fixture Artist" and
         [(t["name"],t["type"]) for t in track["tags"]]==[(TAG,"INSTRUMENT")],"track references")
    code,_,body = request("/uploads/"+COVER)
    need(code==200 and body==thumbnail(),"thumbnail")
    need(request("/api/tracks/2/stream")[0]==404,"unlisted track visible")
    for key in (ORIGINAL,ATTACHMENT):
        need(request("/uploads/"+key)[0] in (401,403,404),"direct download exposed")
    audio = wav(16)
    for first in (0, len(audio)//2, len(audio)-256):
        last = first+255
        code,content_range,body = request("/api/tracks/1/stream",{"Range":f"bytes={first}-{last}"})
        need(code==206 and body==audio[first:last+1] and content_range==f"bytes {first}-{last}/{len(audio)}",
             "range mismatch")
    return {"catalog_items":1,"unlisted_rejected":1,"private_routes_denied":2,"ranges_verified":3}


def counter_map(path):
    return {k:int(v) for k,v in (row.split() for row in path.read_text().splitlines())}


def hard_limit(path, ceiling):
    value = path.read_text().strip()
    need(value.isdecimal() and 0 < int(value) <= ceiling, path.name+" exceeds ceiling")
    return int(value)


def quota_max(root, ratio):
    quota, period = (root/"cpu.max").read_text().split()
    need(quota.isdecimal() and period.isdecimal() and 0<int(quota)<=int(period)*ratio,
         "CPU quota exceeds ceiling")
    return [int(quota),int(period)]


def limits(trial):
    group = CGROUP/f"atsrestore{trial_id(trial)}.slice"
    maximum = hard_limit(group/"memory.max",3*1024**3)
    high = hard_limit(group/"memory.high",2500*1024**2)
    pids_max = hard_limit(group/"pids.max",256)
    need((group/"memory.swap.max").read_text().strip()=="0","swap enabled")
    events = counter_map(group/"memory.events")
    need(events["oom"]==0 and events["oom_kill"]==0,"trial memory fault")
    return {"cpu_max":quota_max(group,1.0),"memory_max":maximum,"memory_high":high,"pids_max":pids_max,
            "memory_current":int((group/"memory.current").read_text()),
            "pids_current":int((group/"pids.current").read_text()), "memory_events":events}


def cpu(trial):
    stem = f"atsrestore{trial_id(trial)}"
    cgroup = Path("/proc/self/cgroup").read_text().strip().removeprefix("0::")
    need(re.fullmatch(r"/"+stem+r"\.slice/"+stem+r"-[a-z0-9-]+\.service",cgroup) and os.geteuid()!=0,
         "outside synthetic probe")
    group = CGROUP/cgroup.lstrip("/")
    quota = quota_max(group,.1)
    before = counter_map(group/"cpu.stat")
    start = time.process_time()
    wall = time.monotonic()
    iterations = 0
    while time.process_time()-start < .16:
        need(time.monotonic()-wall<4,"CPU fixture deadline")
        hashlib.sha256(b"ATS CPU proof"*256).digest()
        iterations+=1
    after = counter_map(group/"cpu.stat")
    nr = after["nr_throttled"]-before["nr_throttled"]
    usec = after["throttled_usec"]-before["throttled_usec"]
    need(iterations>0 and nr>0 and usec>0,"CPU throttling not observed")
    return {"cpu_max":quota,"cpu_seconds":round(time.process_time()-start,3),
            "wall_seconds":round(time.monotonic()-wall,3),"throttled_periods":nr,"throttled_usec":usec}


def main():
    cli = argparse.ArgumentParser()
    sub = cli.add_subparsers(dest="action",required=True)
    check = sub.add_parser("access")
    check.add_argument("role", choices=["app","db"])
    check.add_argument("trial")
    sub.add_parser("http")
    for command in ("cpu","limits"):
        sub.add_parser(command).add_argument("trial")
    args=cli.parse_args()
    if args.action=="access":
        result=access(args.role,args.trial)
    elif args.action=="http":
        result=check_http()
    elif args.action=="cpu":
        result=cpu(args.trial)
    else:
        result=limits(args.trial)
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()
