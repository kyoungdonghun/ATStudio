[WI HEADER]
WI ID: WI-20261213-ATS-073
REQ: REQ-20261213-ATS-006
Agent: sa
Depends On: 072
Blocks: 075
Session: none

[WI SUMMARY]
Why: Dedicated fixed host entry for WI070/071 with safe check-only and duplicate guards
Scope (in/out): Use scripts/deployment/b2_cutover_host/field_host.py. Receive strictly bounded release artifacts and policy metadata in the approved layout. No arbitrary commands, no actual connection.
DoD: Fixed supervised B1 identity/route/SQL/manifest checks, prior+PC binding and WI070 activation. Synthetic tests.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Fixed supervised B1 identity/route/SQL/manifest checks, prior+PC binding and WI070 activation. Synthetic tests.
Performance:
- [ ] Bound tests to disposable local inputs. Retire owned temporary services.
Quality:
- [ ] Verify positive and fail-closed cases as applicable, identify unknowns, prove no unrelated changes and retain sanitized evidence.

[INPUT POINTERS]
Private operator integration reference (read-only preflight, pinned inputs without runtime values, not executable as a standalone script).
```python
from pathlib import Path
import subprocess,json,hashlib,os,re,stat,time,sys,datetime
def run(*args):
 return subprocess.run(args,timeout=16,capture_output=True,check=True).stdout.decode().strip()
def props(unit,fields):
 return dict(line.split('=',1) for line in run('/usr/bin/systemctl','show',unit,'-p',fields).splitlines() if '=' in line)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,lim=1048576):
 p=Path(p);s=p.lstat()
 assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_size<=lim
 return p.read_bytes()
U='atstudio.service'
L=Path('/var/lib/atstudio-b1-final/attempt')
def tag(p):return re.fullmatch('[a-zA-Z0-9._-]{1,70}',p)
def b1cfg():
 b=read(L/'storage-baseline.json',8*1024**2)
 assert sha(b)=='5c7768418855c03f17a04cd581aea6284ceb5244191ef878e03715d766b267d5'
 state=json.loads(b)['b1']['state']
 raw=read(L/'online-v2.json',8*1024**2)
 assert sha(raw)==state['config_sha256'] and state['stage']=='COMPLETE'
 cfg=json.loads(raw)
 assert cfg['online']['schema']=='atstudio_prod' and len(cfg['online']['tables'])==43
 return cfg
cfg=b1cfg()
def sql(query):
 db=cfg['online'];my=db['mysql_binary']
 assert sha(read(my,128*1024**2))==db['mysql_sha256'] and my=='/usr/bin/mysql'
 assert all(s.strip().lower().startswith('select ') for s in query.strip().rstrip(';').split(';'))
 stm='SET SESSION TRANSACTION READ ONLY; START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY; '+query.strip().rstrip(';')+'; ROLLBACK;'
 p=subprocess.run([my,'--defaults-extra-file='+cfg['mysql_defaults_file'],'--batch','--skip-column-names','--raw',db['schema']],input=stm.encode(),capture_output=True,timeout=12)
 if p.returncode:
  print('dbcheck',re.findall(rb'ERROR ([0-9]+)',p.stderr)[:1],re.findall(rb'at line ([0-9]+)',p.stderr)[:1]);sys.exit(1)
 return p.stdout.decode().strip().splitlines()


W=Path(cfg["work_dir"]);S=Path(cfg["state_dir"])
mans=list(W.rglob("manifest.json"))

assert len(mans)==1
raw=read(mans[0],8388608);m=json.loads(raw)
j=json.loads(read(next(S.glob('*.json'))));g=j['last_good']
assert j['stage']=='COMPLETE' and m['capture_id']==j['capture_id']==g['capture_id'] and sha(raw)==g['content_manifest_sha256'] and j['snapshot_id']==g['snapshot_id'] and g['snapshot_id'] in json.loads(read(L/'storage-baseline.json',8388608))['original_snapshots'] and g['content_verified'] and g['inventory_verified']
base=Path(cfg["public_root"])
members={k:v for k,v in m['members'].items() if k.startswith(str(base)+'/') and v['type']=='file'}
def checktree():
 found={}
 for f in base.rglob('*'):
  st=f.lstat()
  if stat.S_ISDIR(st.st_mode):continue
  assert stat.S_ISREG(st.st_mode) and st.st_nlink==1 and str(f) in members and st.st_size==members[str(f)]['size']
  found[str(f)]=(st.st_dev,st.st_ino,st.st_size,st.st_ctime_ns,st.st_mtime_ns)
 assert set(found)==set(members)
 return found

def grant_material():
 day=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()
 assert str(day)=='2026-12-13'
 rows=sql("""SELECT SHA2(u.email,256),u.id,s.id,s.subscription_id,s.started_at,s.expires_at,p.download_per_day,(SELECT COUNT(*) FROM track_downloads d WHERE d.user_id=u.id AND d.downloaded_at>='2026-12-13' AND d.downloaded_at<'2026-12-14') FROM users u JOIN user_subscriptions s ON s.user_id=u.id JOIN subscriptions p ON p.id=s.subscription_id WHERE s.started_at='2026-11-23' AND s.expires_at='2026-12-22' AND s.status='CANCELLED' AND s.billing_cycle='MONTHLY' AND p.download_per_day=5 AND s.pending_subscription_id IS NULL AND s.pending_billing_cycle IS NULL ORDER BY u.id""")
 data=[r.split('\t') for r in rows]
 assert len(data)==30 and all(len(t)==8 and t[7] in '012345' for t in data)
 assert sorted(t[0] for t in data)==roster
 ids=[int(t[1]) for t in data]
 assert ids==sorted(set(ids)) and len(set(t[2] for t in data))==30 and len(set(t[3] for t in data))==1
 a=('B1-ISSUANCE-V1\n'+''.join(f'{i}\n' for i in ids)).encode()
 b=('B1-GRANTS-V1,'+str(day)+'\n'+''.join(','.join(t[1:])+'\n' for t in data)).encode()
 return a,sha(a),b,sha(b)
import credential_host as cred,services,services_render as sr, database, entry, guard, backup_runtime, online_restore,point_owner
roster=json.loads(read(root/'roster.json'))
assert len(grant_material())==4
assert len(checktree())==423 and sum(x['size'] for x in members.values())==10332046007
config=json.loads(read(root/'policy.json'))
cpins=list(config['toss_pins'][j] for j in cred.ROLES)
cred.preflight(cpins)
assert cred.state(cpins)=='VERIFIED'
priorbox=cfg['online']['bridge_dir']
box='/var/lib/atstudio-online-trial/'+uuid.uuid4().hex+'/mailbox'
config.update(previous=priorbox,bridge=box,bundle=root/'bundle',builder=root/'builder',policy_docs={n:read(root/'docs'/n) for n in config['policy_pins']},encrypted_sha256=sha(read(cred.PATH,16384)),smtp_sha256=sha(read('/etc/atstudio-restricted-mail/smtp-auth',256)))
helper=read(root/'helper.jar')
assert sha(helper)==entry.PINS[entry.HELPER]
ddl=read(root/'ddl'/'original.sql')
migrations={n:read(root/'ddl'/n) for n,d in guard.STEPS}
src=sql('SELECT @@server_uuid')[0]
assert database._uuid(src)==src and not os.path.lexists(database.ROOT)
log(['preflight','source','TEST','roster','payload','DB'])
import signal,select
signal.alarm(5600)
import socket,ipaddress,configparser,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
assert cfg["repository_layout"]=="existing-bucket-root" and re.fullmatch(r's3:https://kridc\.object\.iwinv\.kr/[a-z0-9.-]+',cfg['repository']) and cfg['s3_bucket_lookup']=='path'
u=props('atstudio-b1-final.service','IPAddressAllow')['IPAddressAllow'].split()
ips={x[4][0] for x in socket.getaddrinfo('kridc.object.iwinv.kr',443,type=socket.SOCK_STREAM)}
assert len(ips)==2 and all(ip+'/32' in u for ip in ips)
assert all(ipaddress.ip_address(json.loads(run('/usr/sbin/ip','-json','route','get',ip))[0]['prefsrc']).is_private for ip in ips)
assert sha(read(cfg['restic_binary'],180*1024**2))==cfg['restic_sha256']

import cutover,field_service as fs
ct=cutover;ct._guard_files(helper,ddl,migrations)
ct._space(ct._media(members))
assert ct.LOCK.is_file()
auth,private=fs.build(config)
assert set(private)==(sr.Render(auth).runtime.PRIVATE-sr.TOSS)|{'JWT_SECRET'}

import point_link as link
h=link.h
klass='5d07a4689b4b76bb90f4557d6295fd2b9e36d8cb0e272ad073b8a0d8398114c9'
assert link.preflight(entry.JAVA,root/'classes',klass)
store=point_owner.storage
priorpins=json.loads(read(L/'storage-baseline.json',8388608))['original_snapshots']
checkdir=root/'offline';checkdir.mkdir(mode=0o700)
with link._packages():
 target=store.native(cfg,checkdir,lambda:True,h.observer.runtime,h.observer.restore,seconds=170)
 rows=target.rows()
 prior=store.baseline(rows,target.rid)
 assert sorted(priorpins)==prior['snapshots'] and len(priorpins)==15
 assert target.pristine(prior)==rows
 assert not any(k.startswith(('b2-initial-v1/','b2-history-v1/')) for k in rows)
log(['validated','639 objects','15 points','B2 prefixes clear'])

marker=(box.removesuffix('mailbox')+'continuity\n/srv/atstudio-b2/public\n/srv/atstudio-b2/private\n').encode()
assert all(v['size']>0 for v in members.values())
for f in members:link.p.safe('media/public/'+f[len('/srv/atstudio/public/'):])
expiry=4102444799
required=int(time.time())+31*86400
pubfn=link.publisher(config=cfg,prior=prior,members=members,marker=marker,java=entry.JAVA,classes=root/'classes',class_sha256=klass,expiry=expiry,required_until=required,reader=sys.stdin.buffer,writer=sys.stdout.buffer,seconds=4800)
log(['validated','paths','point link'])

secret_length=Path(cfg['password_file']).stat().st_size
assert 32<=secret_length<=4098
for probe in ('previous-sender','previous-app','previous-nginx'):fs._probe(probe)
for path in (ct.BASE,entry.HELPER.parent,*[entry._paths(mode)[3].parent for mode in ('enroll','replay')]):assert not os.path.lexists(path)
assert not any(re.search(r':1331[678]\s',line) for line in run('/usr/bin/ss','-lnt').splitlines())
assert int(re.search(r'MemAvailable:\s+(\d+)',Path('/proc/meminfo').read_text()).group(1))>4100000
assert props('atstudio-b1-final.service','ActiveState')['ActiveState']!='active'
log(['validated','pilot','services','free','internal'])
```
Tier 0 (ordered)
docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1
docs/policies/security-policy.md, docs/policies/quality-gates.md, docs/policies/access-control-policy.md
Tier 2
AGENTS.md, .claude/config/context-injection-rules.json, docs/index.md, .agents/skills/react-best-practices/AGENTS.md, docs/adr/ADR-20261212-001-b2-trial-membership.md
deliverables/user/REQ-20261213-ATS-006.md, deliverables/user/REQ-20261213-ATS-{003,004,005}.md, deliverables/agent/WI-20261213-ATS-{029,032,033,038}-evidence-pack.md
WI069-072
Repro/Logs: build/WI-20261213-ATS-073/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-073-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-073-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-073-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
