"""WI067. Real host controller, callable only by the private approved owner."""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
from pathlib import PurePosixPath
import re
import time

if __package__:
    from .services_render import Render,need,sha,OLD_UNIT,OLD_MAIL,MAIL_ROOT,module
    from .services_linux import (Linux,APP,MAIL,ORDER,OPERATOR,DB,B2DB,NGINX,TRIAL,SYSTEM,SITE,
                                 HTTP,PROXY,GUARD,NG_DROPS,FENCE,USER,drop)
else:
    from services_render import Render,need,sha,OLD_UNIT,OLD_MAIL,MAIL_ROOT,module
    from services_linux import (Linux,APP,MAIL,ORDER,OPERATOR,DB,B2DB,NGINX,TRIAL,SYSTEM,SITE,
                                HTTP,PROXY,GUARD,NG_DROPS,FENCE,USER,drop)

RELEASE='/opt/atstudio/releases/20261212-b2-test'
DOCUMENTS=RELEASE+'-policy/public-policy'
LAUNCH='/opt/atstudio/b2-launch'
CONFIG='/etc/atstudio-b2-launch'
LOCK=CONFIG+'/cutover.lock'
MEDIA='/srv/atstudio-b2'
LEDGER='/var/lib/atstudio-b2-authority/exclusions.v1'
SECRET='/etc/credstore.encrypted/atstudio-b2-test'
MAIL_CONF='/etc/atstudio-restricted-mail'
PORTS={NGINX:{80,443},APP:{18081},MAIL:{19125}}
HEADER=b'ATSTUDIO-B2-EXCLUSIONS-V1\n'
KST=timezone(timedelta(hours=9))


def parent(name):
    return str(PurePosixPath(name).parent)


class Services:
    """Single-use process object. Keep its journal on disk across all errors."""
    def __init__(self,root,auth,*,authority,approved_open,health):
        need(all(callable(fn) for fn in (authority,approved_open,health)))
        self.authority,self.approved_open,self.health=authority,approved_open,health
        self.h=Linux(root)
        self.a=deepcopy(auth)
        self.r=Render(self.a)
        self.phase='new'
        self.active=set(ORDER)
        self.guarded=set()
        self.touched=set()
        self.pids={}
        self.invocations={}
        self.protected={}
        self.sales=False
        self.last=0.

    def _admit(self):
        need(self.authority() is True,'OWNER')

    def _mark(self,event):
        self._admit()
        self.h.stamp(event)
        self.phase=event

    def _fixed(self,path,data,mode=0o444,owner=(0,0)):
        self.h.new(path,data,mode,owner)
        self.protected[path]=sha(data)

    def _tree(self,path,files):
        self.h.newdir(path)
        made={path}
        for name,body in sorted(files.items()):
            parts=name.split('/')
            need(all(k not in ('','.','..') and '\\' not in k for k in parts),'ENTRY')
            folder=path
            for sub in parts[:-1]:
                folder+='/'+sub
                if folder not in made:
                    self.h.newdir(folder)
                    made.add(folder)
            self._fixed(folder+'/'+parts[-1],body)

    def _layout(self):
        b=self.a['bridge']
        c=parent(b)+'/continuity'
        for root in (parent(b),MEDIA,parent(LEDGER)):
            self.h.newdir(root,0o750,(0,USER[1]))
        for name in (b,c,MEDIA+'/public',MEDIA+'/private'):
            self.h.newdir(name,0o700,USER)
        for name in ('requests','claims','responses','captures'):
            self.h.appdir(b+'/'+name)
        self.launcher=module('launch_056.py',self.r.launch['launch_056.py'])
        for n,data in ((c+'/capture.state',self.launcher.empty_bytes()),(c+'/owner.lock',b''),
                       (MEDIA+'/private/.continuity-owner',self.launcher.binding_bytes())):
            self.h.new(n,data,0o600,USER,True)
        self.h.new(LEDGER,HEADER,0o600,USER)
        self.storage=self._identities()

    def _identities(self):
        result={}
        for name,root,box in [('b1','/srv/atstudio',self.a['previous']),('b2',MEDIA,self.a['bridge'])]:
            paths=dict(public=root+'/public',private=root+'/private',mailbox=box,continuity=parent(box)+'/continuity')
            if name=='b2':
                paths['ledger']=LEDGER
            result[name]={k:self.h.identity(v,k=='ledger') for k,v in paths.items()}
        need(len({tuple(v) for group in result.values() for v in group.values()})==9,'INODES')
        return result

    def _verify_artifacts(self):
        for name,digest in self.protected.items():
            need(sha(self.h.read(name,100*1024**2))==digest,'STAGE_DRIFT')
        need(sha(self.h.read(SECRET))==self.a['encrypted_sha256'],'CREDENTIAL')
        need(self.storage==self._identities(),'STORAGE_DRIFT')
        bridge=parent(self.a['bridge'])
        for n,data in ((bridge+'/continuity/capture.state',self.launcher.empty_bytes()),
                       (bridge+'/continuity/owner.lock',b''),
                       (MEDIA+'/private/.continuity-owner',self.launcher.binding_bytes())):
            need(self.h.read(n,2048,True)==data,'BINDING')

    def _observe(self):
        self._admit()
        states=self.h.states()
        for unit in self.active|{DB,OPERATOR}:
            call=states[unit]['InvocationID']
            need(re.fullmatch('[a-f0-9]{32}',call) and self.invocations.setdefault(unit,call)==call,
                 'RESTARTED')
        for unit in (DB,OPERATOR):
            pid=self.h.live(unit,states[unit])
            need(self.pids.setdefault(unit,pid)==pid,'UNRELATED_RESTART')
        need(states[TRIAL]['UnitFileState']=='disabled','TRIAL_ENABLED')
        self.h.idle(TRIAL,states[TRIAL])
        ports=self.h.ports()
        need(13306 in ports,'B1_DATABASE')
        for unit in ORDER:
            current=states[unit]
            if unit in self.active:
                pid=self.h.live(unit,current)
                need(PORTS[unit]<=ports and self.pids.setdefault(unit,pid)==pid,'LISTENER')
            else:
                self.h.idle(unit,current)
                need(not PORTS[unit]&ports,'STILL_BOUND')
            if unit!=NGINX:
                need(current['FragmentPath']==SYSTEM+unit,'FRAGMENT')
            if self.phase=='new' and unit==APP:
                need(current['UnitFileState']=='enabled','B1_ENABLED')
            names=list(NG_DROPS if unit==NGINX else ())
            if unit==MAIL and self.sales:
                names.extend(self.r.drops)
            if unit in self.guarded:
                names.append(GUARD)
                need(self.h.read(drop(unit,GUARD))==FENCE and current['RefuseManualStart']=='yes'
                     and current['Restart']=='no','RESTART')
            else:
                need(current['RefuseManualStart']=='no','BLOCKED')
            need(current['DropInPaths'].split()==[drop(unit,n) for n in names],'DROPINS')
        need(sha(self.h.read(SYSTEM+MAIL))==OLD_MAIL,'SENDER_UNIT')
        need(sha(self.h.read(SYSTEM+APP))==(sha(self.r.unit) if APP in self.touched else OLD_UNIT),'APP_UNIT')
        need(sha(self.h.read(SITE))==(self.a['nginx_sha256'] if NGINX in self.touched
                                     else self.r.nginx.PILOT_SHA),'SITE_DRIFT')
        for path,digest in [(HTTP,self.r.nginx.HTTP_SHA),(PROXY,self.r.nginx.PROXY_SHA)]:
            need(sha(self.h.read(path))==digest,'PROXY_DRIFT')
        if self.guarded:
            need(self.h.read(LOCK)==b'WI067\n','MARKER')
        # Never accept a mixed view of an old service and a replacement listener.
        need(self.h.states()==states,'SERVICE_RACE')
        self.last=time.monotonic()
        return True

    def stage(self):
        need(self.phase=='new','REPLAY')
        self._observe()
        site=self.r.site(tuple(self.h.read(k) for k in (SITE,HTTP,PROXY)))
        need(sha(self.h.read(SECRET))==self.a['encrypted_sha256'],'CREDENTIAL')
        for name in (CONFIG,LAUNCH,RELEASE,parent(DOCUMENTS),MAIL_ROOT,MEDIA,parent(LEDGER),
                     parent(self.a['bridge']),SITE+'.wi067-offline',SYSTEM+APP+'.wi067-offline',
                     MAIL_CONF+'/routing-view',MAIL_CONF+'/sales-policy.json',MAIL_CONF+'/sales-artifacts.json'):
            self.h.absent(name)
        for unit in ORDER:
            self.h.absent(drop(unit,GUARD))
            self.h.absent(drop(unit,GUARD)+'.wi067-retired')
        self._mark('stage-claim')
        self.h.newdir(CONFIG,0o750,(0,USER[1]))
        self._fixed(LOCK,b'WI067\n',0o400)
        self._tree(RELEASE,self.r.web)
        self.h.newdir(parent(DOCUMENTS))
        self._tree(DOCUMENTS,self.a['policy_docs'])
        self._tree(LAUNCH,self.r.launch)
        self._tree(MAIL_ROOT,{n:self.r.mail[n] for n in ('relay.py',*self.r.mail_code)})
        self._fixed(SITE+'.wi067-offline',site,0o600)
        self._fixed(SYSTEM+APP+'.wi067-offline',self.r.unit)
        self._layout()
        self._verify_artifacts()
        self._observe()
        self._mark('staged')
        return True

    def stop_b1(self):
        need(self.phase=='staged','ORDER')
        self._observe()
        self._verify_artifacts()
        self._mark('stop-claim')
        for unit in ORDER:
            self.h.put_drop(unit,GUARD,FENCE)
            self.guarded.add(unit)
        self.h.action('reload')
        self._observe()
        for unit in ORDER:
            self._admit()
            started=time.monotonic_ns()//1000
            self.h.action('stop',unit)
            ended=time.monotonic_ns()//1000
            # The stock Java process can translate systemd's SIGTERM into a numeric exit.
            # This is the only operation allowed to reconcile that exact failed unit.
            if unit==APP and self.h.states()[APP]['ActiveState']=='failed':
                need(self.phase=='stop-claim' and self.active=={APP,MAIL}
                     and self.guarded==set(ORDER) and not self.sales and not self.touched,'B1_STOP')
                self._admit()
                self.h.reconcile_java(self.pids[APP],self.invocations[APP],started,ended,self._admit)
            self.pids.pop(unit)
            self.invocations.pop(unit)
            self.active.remove(unit)
            self._observe()
        self._mark('fenced')
        return self.fenced()

    def fenced(self):
        need(self.phase in ('fenced','bound') and not self.active and self.guarded==set(ORDER),'PHASE')
        return self._observe()

    def fast_fence(self):
        self._admit()
        need(self.phase in ('fenced','bound') and not self.active and self.guarded==set(ORDER),'PHASE')
        if time.monotonic()-self.last>=1:
            return self.fenced()
        return True

    def _swap(self,unit,back=False):
        n,old,new=((SYSTEM+APP,OLD_UNIT,sha(self.r.unit)) if unit==APP else
                   (SITE,self.r.nginx.PILOT_SHA,self.a['nginx_sha256']))
        self.h.exchange(n,new if back else old,old if back else new)
        if back:
            self.touched.remove(unit)
        else:
            self.touched.add(unit)
            self.protected[n]=self.protected.pop(n+'.wi067-offline')

    def stage_activation(self,db,db_pins,private):
        need(self.phase=='fenced','ORDER')
        self.fenced()
        self._verify_artifacts()
        env,approval,policy=self.r.launch_fields(db,db_pins,private,self.storage)
        need(self.h.read(MAIL_CONF+'/smtp-auth',64)==private['MAIL_PASSWORD'].encode(),'SMTP_HOP')
        need(re.fullmatch(re.escape(HEADER)+rb'PILOT:[a-f0-9]{64} [a-f0-9]{64}\n',
                          self.h.read(LEDGER,256,True)),'PILOT_REQUIRED')
        self._mark('bind-claim')
        self._fixed(CONFIG+'/non-toss.env',env,0o600)
        self._fixed(CONFIG+'/approval.json',approval,0o440,(0,USER[1]))
        self._fixed(MAIL_CONF+'/sales-policy.json',policy,0o400)
        self._fixed(MAIL_CONF+'/sales-artifacts.json',self.r.mail['sales-artifacts.json'],0o400)
        view=MAIL_CONF+'/routing-view'
        for path in (view,view+'/routing-pins'):
            self.h.newdir(path,0o555)
        self._fixed(view+'/routing-pins/service.sha256',(self.a['service_sha256']+'\n').encode())
        for name,data in self.r.drops.items():
            self.h.put_drop(MAIL,name,data)
            self.protected[drop(MAIL,name)]=sha(data)
        self.sales=True
        self._swap(APP)
        self._swap(NGINX)
        self.h.action('reload')
        self._observe()
        # Both old fragments are durably retained. A syntax failure still permits
        # owner-approved pre-admission recovery after a fresh stopped-state check.
        self._mark('bound-unchecked')
        self.h.action('check')
        self._verify_artifacts()
        self._mark('bound')
        return self.fenced()

    def _start(self,unit,probe):
        self._admit()
        self.h.retire_drop(unit,GUARD,FENCE)
        self.guarded.remove(unit)
        self.h.action('reload')
        self.h.action('start',unit)
        self.active.add(unit)
        need(self.health(probe) is True,'UNHEALTHY')
        self._observe()

    def _quarantine(self):
        """Close B2 ingress and stop only B2 units whose start was attempted.

        No attempt to restart B1 or to repeat the external OPEN decision.
        """
        self.phase='quarantine-hold'
        pending=[u for u in ORDER if u not in self.guarded]
        for unit in pending:
            self.h.put_drop(unit,GUARD,FENCE)
            self.guarded.add(unit)
        self.h.action('reload')
        for unit in pending:
            self.h.action('stop',unit)
            self.pids.pop(unit,None)
            self.invocations.pop(unit,None)
            self.active.discard(unit)
        self._observe()
        self.h.stamp('quarantined')
        self.phase='quarantined'

    def activate(self):
        need(self.phase=='bound','ORDER')
        self.fenced()
        self._verify_artifacts()
        need(datetime.now(KST).date().isoformat()==self.a['manifest']['effective'],'TODAY')
        self.h.action('check')
        # Even an ambiguous OPEN witness consumes permission to roll back here.
        self._mark('open-claim')
        need(self.approved_open() is True,'OPEN')
        self._mark('open')
        try:
            for unit,probe in ((MAIL,'sender'),(APP,'app'),(NGINX,'nginx')):
                self._start(unit,probe)
            self._mark('active')
        except BaseException:
            self._quarantine()
            raise
        return True

    def resume_b1(self,safe_to_resume):
        """Only for an independently proven pre-admission state. Never automatic."""
        if self.phase=='bound-unchecked':
            need(not self.active and self.guarded==set(ORDER),'PHASE')
            self._observe()
        else:
            self.fenced()
        need(safe_to_resume() is True,'RECOVERY_HOLD')
        self._mark('recovery-claim')
        if self.sales:
            for unit in (NGINX,APP):
                self._swap(unit,True)
            for name,data in self.r.drops.items():
                self.h.retire_drop(MAIL,name,data)
            self.sales=False
            self.h.action('reload')
        self._observe()
        self.h.action('check')
        for unit,probe in ((MAIL,'previous-sender'),(APP,'previous-app'),(NGINX,'previous-nginx')):
            self._start(unit,probe)
        self._mark('recovered')
        return True
