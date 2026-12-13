"""WI067. Pure receipt checks and bounded release renderers. No ambient secrets."""
import base64
from datetime import date
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import stat
from types import ModuleType
from zipfile import ZipFile

PINS={
    'runtime.py':'dd987f3f4acbe15b6dc8e2dd0d292a86a7789fb395cee6f63852f4a7d7fe50e0',
    'policy_046.py':'7f426ffe94578bda9c28c5037c1feb08adbefff692b3790271701a2cdbf7f562',
    'release.zip':'648bf06c3772ddadad7354595b8591d28dfee39c847bacebe43cd33dca0b70a0',
    'mail.zip':'d89b841b6dd8d5af96f17b3636835ad2c11007f8942702a5108107399aed77f3',
    'render_with_policy_v2.py':'9b305894340397fb970aaa9dbfc5be118a0807b6a8a1b5ba222d20ddb5a5464a',
}
BUILDER='5763a02bf8b40c3f5a0cdf596bf415a598a7ef286e6f9035fa77d761b63b67ef'
APP='39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876'
OLD_UNIT='e2510e30d897f72eb3315dcf9050cfa8b8604d49be7cc73a628f0e08a625c57e'
OLD_MAIL='34edb6f7b11a62a05f7ef8889604c4c3d8434b12713552e533c5dacd695b0294'
NGINX_SHA='a7fc79276d2a4b59f817f059a59ad194cb9da9cf8dfc2256b51ba45f3b1340ac'
AUTH={'previous','bridge','bundle','builder','consent','manifest','pins','service_sha256',
      'policy_docs','policy_pins','nginx_sha256','encrypted_sha256'}
TOSS={'TOSS_CLIENT_KEY','TOSS_SECRET_KEY'}
LOGIN={'SPRING_DATASOURCE_'+k for k in ('URL','USERNAME','PASSWORD')}
URL='jdbc:mysql://127.0.0.1:13316/atstudio_prod?serverTimezone=Asia/Seoul&characterEncoding=UTF-8&zeroDateTimeBehavior=convertToNull'
SMTP='MAIL_PASSWORD'
CONTACT='APP_MAIL_BILLING_CONTACT_EMAIL'
MAIL_ROOT='/opt/atstudio/restricted-mail-b2-046'
MAIL_BIND=('[Service]\nBindReadOnlyPaths='+MAIL_ROOT+':/opt/atstudio/restricted-mail\n'
           'InaccessiblePaths=-/srv/atstudio-b2 -/var/lib/atstudio-b2-authority\n'
           'StandardOutput=null\nStandardError=null\n').encode()


class Hold(Exception):
    pass


def need(ok,code='SERVICE_HOLD'):
    if not ok:
        raise Hold(code)


def sha(raw):
    return sha256(raw).hexdigest()


def pin(value):
    need(type(value) is str and re.fullmatch('[a-f0-9]{64}',value),'PIN')
    return value


def trusted(path,digest):
    path=Path(path)
    s=path.lstat()
    need(path.resolve(strict=True)==path and stat.S_ISREG(s.st_mode) and s.st_nlink==1
         and 0<s.st_size<=100*1024*1024,'INPUT')
    data=path.read_bytes()
    need(sha(data)==pin(digest),'ARTIFACT')
    return data


def module(name,data):
    result=ModuleType(Path(name).stem)
    result.__file__=str(name)
    exec(compile(data,str(name),'exec'),vars(result))
    return result


def archive(data,count):
    with ZipFile(io.BytesIO(data)) as z:
        need(len(z.namelist())==len(set(z.namelist()))==count,'ARCHIVE')
        return {n:z.read(n) for n in z.namelist()}


class Render:
    def __init__(self,auth):
        need(type(auth) is dict and set(auth)==AUTH,'AUTH')
        self.auth=auth
        for name in ('service_sha256','nginx_sha256','encrypted_sha256'):
            pin(auth[name])
        self.bundle={n:trusted(auth['bundle']/n,v) for n,v in PINS.items()}
        b=auth['builder']/'build_056.py'
        builder=module(b,trusted(b,BUILDER))
        generated=builder.render(auth['previous'],auth['bridge'])
        self.unit=generated['atstudio.service']
        self.launch={'launch_056.py':generated['launch_056.py'],
                     **{k:self.bundle[k] for k in ('runtime.py','policy_046.py')}}
        self.runtime=module('runtime.py',self.launch['runtime.py'])
        self.policy=module('policy_046.py',self.launch['policy_046.py'])
        self.nginx=module('render_with_policy_v2.py',self.bundle['render_with_policy_v2.py'])
        self.web=archive(self.bundle.pop('release.zip'),153)
        self.mail=archive(self.bundle.pop('mail.zip'),6)
        self.mail['app.jar']=self.web['app.jar']
        self.mail_code=json.loads(self.mail['sales-artifacts.json'])
        need(sha(self.web['app.jar'])==APP and self.mail_code['app.jar']==APP
             and all(sha(self.mail[n])==v for n,v in self.mail_code.items()),'MAIL')
        self.drops={'70-b2-routing.conf':self.mail['mail-vault.conf'],
                    '71-b2-artifacts.conf':MAIL_BIND,'72-b2-sales.conf':self.mail['operational.conf']}
        need(set(auth['pins'])==self.runtime.PRIVATE|{'policy'}
             and all(pin(v) for v in auth['pins'].values()),'PRIVATE_KEYS')
        self.verify_policy()

    def verify_policy(self):
        a=self.auth
        self.runtime.verify_policy(a['consent'],a['manifest'],a['pins']['policy'])
        need(set(a['policy_docs'])==set(a['policy_pins'])=={'privacy.html','terms.html'},'PUBLIC_POLICY')
        effective=a['manifest']['effective']
        need(date.fromisoformat(effective).isoformat()==effective,'DATE')
        for name,data in a['policy_docs'].items():
            need(type(data) is bytes and 0<len(data)<1024**2 and effective.encode() in data
                 and sha(data)==pin(a['policy_pins'][name]),'PUBLIC_DIGEST')

    def site(self,original):
        candidate=self.nginx.render_candidate(*original)
        need(sha(candidate)==self.auth['nginx_sha256']==NGINX_SHA,'NGINX_DIGEST')
        return candidate

    def launch_fields(self,db,db_pins,private,storage):
        a=self.auth
        self.verify_policy()
        need(set(db)==set(db_pins)==LOGIN and db['SPRING_DATASOURCE_URL']==URL
             and re.fullmatch('[A-Za-z0-9_]{1,32}',db['SPRING_DATASOURCE_USERNAME'])
             and db['SPRING_DATASOURCE_USERNAME'].lower()!='root','LOGIN')
        need(set(private)==(self.runtime.PRIVATE-TOSS)|{'JWT_SECRET'},'NON_TOSS')
        need(len(base64.b64decode(private['JWT_SECRET'],validate=True))>=32,'JWT')
        need(private['PAYMENT_BILLING_KEY_ACTIVE_KEY_ID']==private['PAYMENT_BILLING_KEY_0_ID']
             and re.fullmatch('[A-Za-z0-9][A-Za-z0-9._-]{0,63}',private['PAYMENT_BILLING_KEY_0_ID'])
             and re.fullmatch('[a-zA-Z0-9_-]{43}',private[SMTP])
             and len({private[SMTP],private['PAYMENT_BILLING_KEY_0_SECRET'],
                      private['JWT_SECRET'],db['SPRING_DATASOURCE_PASSWORD']})==4,'SEPARATION')
        hashes=dict(db_pins,JWT_SECRET=sha(private['JWT_SECRET'].encode()))
        env=[]
        for k,v in sorted((db|private).items()):
            need(type(v) is str and v.strip()==v and 0<len(v)<=2048 and v.isprintable()
                 and not any(c in v for c in ('$',chr(92),'"','\x27','#{','%')),'ENV_VALUE')
            need(sha(v.encode())==pin(hashes[k] if k in hashes else a['pins'][k]),'ENV_PIN')
            env.append(k+'="'+v+'"\n')
        policy=self.policy.relay_policy(private[CONTACT],approved_contact_sha=a['pins'][CONTACT])
        context=dict(pins=a['pins'],manifest=a['manifest'],consent=a['consent'],database=hashes,
                     bridge=a['bridge'],continuity=a['bridge'].removesuffix('mailbox')+'continuity',
                     storage=storage,sender_sha256=PINS['mail.zip'])
        def encoded(obj):
            return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
        need(len(encoded(context))<=2*1024**2,'APPROVAL_SIZE')
        return ''.join(env).encode(),encoded(context),encoded(policy)
