"""Stage private bounded WI010 bundle or launch its no-ptrace native completion."""
import hashlib,io,ipaddress,json,os,re,socket,subprocess,sys,time,zipfile
from pathlib import Path
base=Path('/var/lib/atstudio-backup/wi010-retained');old=Path('/var/lib/atstudio-backup/wi009-pilot-20261203')
act,digest=sys.argv[1:];assert act in ('preflight','complete') and re.fullmatch('[0-9a-f]{64}',digest)
code=base/('code-'+digest);os.umask(0o077)
if act=='preflight':
 data=sys.stdin.buffer.read(800001);assert 0<len(data)<=800000 and hashlib.sha256(data).hexdigest()==digest
 base.mkdir(mode=0o700,parents=True,exist_ok=True)
 assert not (base/'activated.json').exists()
 for q in (base,*base.parents):assert not q.is_symlink() and q.stat().st_uid==0 and not q.stat().st_mode&0o022
 (base/'completed').mkdir(mode=0o700,exist_ok=True);(base/'evidence').mkdir(mode=0o700,exist_ok=True);code.mkdir(mode=0o700,exist_ok=True)
 z=zipfile.ZipFile(io.BytesIO(data));names=z.namelist()
 assert len(names)==len(set(names)) and all(re.fullmatch(r'[a-z0-9_-]+\.(?:md|json|py)',n) for n in names)
 for n in names:
  raw=z.read(n);q=code/n
  if not q.exists():
   with q.open('xb') as f:f.write(raw)
   q.chmod(0o500 if n.endswith('.py') else 0o400)
  assert q.read_bytes()==raw
 p=subprocess.run(['/usr/bin/python3','-s','-B',str(code/'retained_job.py'),'preflight'])
 if p.returncode==0:(code/'.ready').touch(mode=0o400)
 raise SystemExit(p.returncode)
assert act=='complete' and (code/'.ready').is_file()
m=json.loads((old/'capture.entered').read_bytes());cfgs=[q for q in old.glob('inputs-*/online-v2.json') if hashlib.sha256(q.read_bytes()).hexdigest()==m['config_sha256']];assert len(cfgs)==1
c=json.loads(cfgs[0].read_bytes());gid='atstudio-wi010-retained.service';watch='atstudio-wi010-cache-watch.service'
assert not (base/'completed'/'d00f37964a464153aa98007f067dc009').exists() and not (base/'recovery-entered.json').exists()
for u in [gid,watch]:
 out=subprocess.run(['systemctl','show',u,'-p','LoadState','--value'],capture_output=True,text=True)
 assert out.stdout.strip()=='not-found'
allowed={ipaddress.ip_address(v[4][0]) for v in socket.getaddrinfo('kridc.object.iwinv.kr',443)}
dns={ipaddress.ip_address(x.split()[1]) for x in Path('/etc/resolv.conf').read_text().splitlines() if x.startswith('nameserver ')}
assert dns and all(x.is_loopback for x in dns) and 1<=len(allowed)<=4
nets=sorted(str(a)+'/'+str(a.max_prefixlen) for a in allowed|dns)
common=['Type=exec','User=root','Group=root','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=yes','PrivateTmp=yes','Restart=no','Delegate=no','KillMode=control-group','TimeoutStopSec=4','MemorySwapMax=0','Nice=10','LimitCORE=0','UMask=0077']
def start(u,props,argv):
 return subprocess.run(['systemd-run','--quiet','--unit='+u,*['--property='+v for v in common+props],'--',*argv],check=True)
def prop(u,k):return subprocess.check_output(['systemctl','show',u,'--property='+k,'--value'],text=True).strip()
with (base/'activated.json').open('x') as f:json.dump({'sha256':digest},f)
allowed_dirs=[base,Path(c['state_dir']),Path(c['online']['bridge_dir']),Path(c['lock_file']).parent,Path(c['cache_dir']),Path(c['temp_dir'])]
before=json.loads((Path(c['state_dir'])/'live-service-ledger'/'attempt-d00f37964a464153aa98007f067dc009'/'before.json').read_bytes())
masks=[v for row in before.values() for v in (f"/proc/{int(row['pid'])}/mem",f"/proc/{int(row['pid'])}/task")]
props=['InaccessiblePaths='+' '.join(masks),'ProtectControlGroups=yes','RuntimeMaxSec=1800','MemoryHigh=768M','MemoryMax=1G','TasksMax=128','CPUQuota=100%','IOWeight=25','IOSchedulingClass=best-effort','IOSchedulingPriority=7','IPAddressDeny=any','IPAddressAllow='+' '.join(nets),'RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6','CapabilityBoundingSet=CAP_CHOWN CAP_DAC_OVERRIDE CAP_DAC_READ_SEARCH CAP_FOWNER','SystemCallFilter=~ptrace process_vm_readv process_vm_writev','SystemCallErrorNumber=EPERM','ReadWritePaths='+' '.join(map(str,allowed_dirs)),'ReadOnlyPaths='+str(code),'Environment=WI010_STARTED='+str(time.monotonic())+' PYTHONDONTWRITEBYTECODE=1 GOMAXPROCS=1']
start(gid,props,['/usr/bin/python3','-s','-B',str(code/'retained_job.py'),'complete'])
inv=prop(gid,'InvocationID');assert re.fullmatch('[0-9a-f]{32}',inv)
cg='/sys/fs/cgroup/system.slice/'+gid
for _ in range(40):
 r=subprocess.run(['/usr/sbin/bpftool','-j','cgroup','show',cg,'effective'],capture_output=True)
 if r.returncode==0 and r.stdout.strip().startswith(b'['):
  types={v['attach_type'] for v in json.loads(r.stdout)}
  if types & {'ingress','cgroup_inet_ingress'} and types & {'egress','cgroup_inet_egress'}:break
 time.sleep(.05)
else:raise RuntimeError('BPF_BINDINGS')
(base/('bpf-'+inv)).touch(mode=0o400)
watch_lib=Path('/run/atstudio-wi010-watch-lib-'+digest)
watch_lib.mkdir(mode=0o755,exist_ok=False);watch_lib.chmod(0o755)
for name in ('watch_cache.py','scope_cache.py'):
 target=watch_lib/name
 with target.open('xb') as f:f.write((code/name).read_bytes())
 target.chmod(0o444)
sensitive=['/root','/home','/var/lib/atstudio-online-trial','/var/lib/atstudio-backup','/srv/atstudio','/opt/atstudio','/etc/atstudio',*[c[k] for k in ('aws_credentials_file','password_file','mysql_defaults_file')]]
props=['Type=exec','DynamicUser=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=yes','ProtectControlGroups=yes','PrivateTmp=yes','PrivateDevices=yes','RuntimeMaxSec=1810','TimeoutStopSec=4','MemoryHigh=48M','MemoryMax=96M','MemorySwapMax=0','TasksMax=16','CPUQuota=15%','CapabilityBoundingSet=','PrivateNetwork=yes','IPAddressDeny=any','RestrictAddressFamilies=AF_UNIX','OpenFile='+cg+'/memory.reclaim:cache-reclaim','RuntimeDirectory=atstudio-wi010-watch-recovery','RuntimeDirectoryPreserve=yes','RuntimeDirectoryMode=0700','ProtectProc=invisible','InaccessiblePaths='+' '.join('-'+x for x in set(sensitive))]
subprocess.run(['systemd-run','--quiet','--unit='+watch,*['--property='+v for v in props],'--','/usr/bin/python3','-s','-B',str(watch_lib/'watch_cache.py'),'recovery',inv],check=True)
print('RETAINED_SCOPE_STARTED',flush=True)
