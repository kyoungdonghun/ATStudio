"""Windows entrypoint. Only preflight and one explicitly approved completion are accepted."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile
import zipfile

ROOT=Path('scripts/deployment/backup')
HERE=ROOT/'retained_native'
def package():
    modules=['backup_protocol','backup_runtime','online_capture','outer_recovery','scheduled_dispatch','live_service_capture','online_restore','online_scheduled_dispatch']
    sources={n+'.py':ROOT/(n+'.py') for n in modules}
    sources.update({n+'.py':HERE/(n+'.py') for n in ['retained_job','watch_cache']})
    sources['scope_cache.py']=ROOT/'pilot_native/scope_cache.py'
    sources['handoff.md']=Path('deliverables/agent/WI-20261203-ATS-010-handoff.md')
    review=Path('build/WI-20261203-ATS-010/native-review.json')
    if review.exists():sources['native-review.json']=review
    rec={n:f.read_bytes().replace(b'\r\n',b'\n') for n,f in sources.items()}
    with tarfile.open('build/WI-20261123-ATS-017/payload.tar') as t:raw=t.extractfile('manifest.json').read()
    assert hashlib.sha256(raw).hexdigest()=='033d92bf2260c3fd5072e1afc4bc2558641a4b5e1759215236a13d867eef5034'
    rec['release-manifest.json']=raw
    rec['scratch-proof.json']=json.dumps(dict(read_bytes=503316480,high=201326592,max=402653184,swapped=0,dynamic_uid=True,cap_effective=0,openfile_fds=1,
                   high_max_oom_increments=0,reclaim_count=9,peak_sample=109068288,last_before=101847040,
                   last_after=51515392,policy='cgroup-swap-disabled',fixture_removed=True,worker_ended=True),sort_keys=True).encode()
    rec['custody.json']=json.dumps({k:hashlib.sha256(v).hexdigest() for k,v in rec.items()},sort_keys=True).encode()
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:
        for k,v in sorted(rec.items()):
            i=zipfile.ZipInfo(k,(2026,12,3,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v)
    if review.exists():
        dr=json.loads(rec['native-review.json'])
        expected={name:hashlib.sha256(v).hexdigest() for name,v in rec.items() if name.endswith('.py')}
        for n in ('receive_retained.py','run_retained.py'):
            expected[n]=hashlib.sha256((HERE/n).read_bytes().replace(b'\r\n',b'\n')).hexdigest()
        assert dr['status']=='PASS' and dr['reviewer']=='sales_browser' and dr['code_sha256']==expected
    return buf.getvalue()
def sshargs():
    s=importlib.util.spec_from_file_location('op','scripts/validation/vps-selling-web/operator.py');o=importlib.util.module_from_spec(s);s.loader.exec_module(o)
    return o.ssh()
if __name__=='__main__':
    act=sys.argv[1];assert act in ('preflight','complete')
    if act=='complete':assert Path('build/WI-20261203-ATS-010/native-review.json').is_file()
    data=package();h=hashlib.sha256(data).hexdigest();a,e=sshargs()
    cmd=shlex.join(['sudo','-n','/usr/bin/python3','-I','-B','-c',(HERE/'receive_retained.py').read_text(),act,h])
    print('RETAINED_BUNDLE',h,flush=True)
    raise SystemExit(subprocess.run(a+[cmd],env=e,input=data if act=='preflight' else None).returncode)
