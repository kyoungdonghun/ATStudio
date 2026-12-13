"""WI058. Bounded, private B2 admission archive. No live data in this module."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct

MAX = 12_000_000_000
HEADER = b'ATSTUDIO-B2-INITIAL-1\n'
LIMIT = 16*1024*1024
CHUNK = 1024*1024
APP = '39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876'
UI = '1d3bddfcd688872504ca4dc0bb492b9624d1043922940c604b6c969e3f387494'
SCHEMA = '40418c29ac181f8d020a4fcc46f08cf99ede9cd92ee8cc53627c8c4a7e34b78d'
DDL = {
    'original.sql':'60f3e427a26a56aa155437f141d92cb440b5255edfb6483a615fccd80261acd4',
    'manual-wi007-billing-mail.sql':'81effb9b0a89dff8b030f59d2bc5e863ee7038233b3222bb2e4b68adbd00384f',
    'manual-wi20261203-001-subscription-pricing.sql':'7801d2e3d20d11bc77a733e946eeb5af11cba1d0c8a1357d0cb5353336174eef',
    'manual-wi20261203-002-mail-campaigns.sql':'b42c3e1f6357841a9d7c4da1681a1e1eb7db1308536b8cf8afccbd5d8d0779d1',
    'manual-wi20261203-003-operational-mail.sql':'e7460ad537e07f7210291254b836492789ef4442503f50ccbed11131c0353792',
    'manual-wi20261212-011-b2-trial.sql':'8058db7b43f0e5f2003aadea116bcbdf286d2bfbd56623c7c96b8b529ffbdd72',
}
TABLES = set("""admin_operation_audit_logs admin_subscription_corrections album_likes album_tracks albums answers
b2_trial_control b2_trial_file_cleanup b2_trial_members billing_agreements billing_mail_notices
campaign_recipients company_certification_audit_logs company_certification_documents company_certifications
email_verification_tokens licenses likes mail_campaigns marketing_choices notice_attachments notices
password_reset_tokens payment_entitlement_corrections payment_operation_audit_logs payment_orders payment_receipts
payment_reconciliation_incidents payment_refunds payment_settlement_import_attempts payment_settlements playlist_tracks
playlists question_attachments questions site_settings social_accounts storage_mutations subscription_payments
subscription_price_changes subscription_price_decisions subscriptions tags track_downloads track_tags tracks
user_consents user_subscriptions users whitelist_channels whitelist_export_batches whitelist_export_items""".split())
DB = {'database.sql','bindings.json','counters.json'}
DIRS = {'db','ddl','media/public','media/private','release','authority'}


class Hold(Exception):
    pass


def need(condition,code='POINT_HOLD'):
    if not condition:
        raise Hold(code)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def exact(pin):
    need(type(pin) is str and re.fullmatch('[0-9a-f]{64}',pin),'PIN')
    return pin


def encoded(data):
    return json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()


def canonical(raw,newline=False):
    obj = json.loads(raw)
    need(encoded(obj)+(b'\n' if newline else b'') == raw,'CANONICAL')
    return obj


def safe(name):
    need(type(name) is str and 0 < len(name) <= 2048 and name.isprintable() and
         not any(c in name for c in '\\:') and len(name.split('/')) <= 24,'PATH')
    for token in name.split('/'):
        need(token not in ('','.','..') and not token.endswith((' ','.')) and
             not re.fullmatch(r'(CON|PRN|AUX|NUL|COM\d|LPT\d)(\..*)?',token,re.I),'PATH')


def directory(path):
    need(path.is_absolute() and path.resolve(strict=True)==path and path.is_dir(),'DIRECTORY')
    for component in (path,*path.parents):
        s = component.lstat()
        need(stat.S_ISDIR(s.st_mode) and not getattr(s,'st_file_attributes',0)&0x400,'DIRECTORY')


def ordinary(s):
    need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0 <= s.st_size <= MAX
         and not getattr(s,'st_file_attributes',0)&0x400,'FILE')


def bounded(path,cap):
    s = path.lstat()
    ordinary(s)
    need(0 < s.st_size <= cap,'SIZE')
    with path.open('rb') as fh:
        need(os.path.samestat(s,os.fstat(fh.fileno())),'INODE')
        raw = fh.read(cap+1)
    need(len(raw)==s.st_size,'CHANGED')
    return raw


def inspect(path,tick,write=None):
    tick()
    before = path.lstat()
    ordinary(before)
    size = 0
    h = hashlib.sha256()
    flags = os.O_RDONLY | getattr(os,'O_NOFOLLOW',0) | getattr(os,'O_BINARY',0) | getattr(os,'O_NONBLOCK',0)
    with os.fdopen(os.open(path,flags),'rb') as f:
        need(os.path.samestat(before,os.fstat(f.fileno())),'INODE')
        while block := f.read(CHUNK):
            tick()
            size += len(block)
            need(size <= before.st_size,'GROWTH')
            h.update(block)
            if write is not None:
                need(write(block)==len(block),'SHORT_WRITE')
    after = path.lstat()
    ordinary(after)
    need(os.path.samestat(before,after) and size==before.st_size==after.st_size and
         before.st_mtime_ns==after.st_mtime_ns,'CHANGED')
    return [size,h.hexdigest()]


def database(db,ledger):
    meta = canonical(bounded(db/'bindings.json',4096),True)
    counters = canonical(bounded(db/'counters.json',8192),True)
    sql = bounded(db/'database.sql',32*1024**2)
    need(set(counters)==TABLES and len(TABLES)==52 and
         sum(n is None for n in counters.values())==8 and
         all(n is None or type(n) is int and 0<n<2**63 for n in counters.values()),'COUNTERS')
    fields = {'jar_sha256','schema_sha256','settings_sha256','original_rows_sha256',
              'database_sha256','counters_sha256','seal_head','roster_sha256','grants_sha256'}
    need(set(meta)==fields|{'version','tables','pilots','rows','published'} and
         all(exact(meta[k]) for k in fields),'DATABASE_FIELDS')
    need(meta['version']=='ATSTUDIO-B2-INITIAL-DB-V1' and meta['tables']==52 and meta['pilots']==30
         and meta['jar_sha256']==APP and meta['schema_sha256']==SCHEMA and
         meta['database_sha256']==digest(sql) and meta['counters_sha256']==digest(encoded(counters)+b'\n'),
         'DB_BINDING')
    rows = sql.splitlines()
    need(sql.startswith(b'START TRANSACTION;\n') and sql.endswith(b'COMMIT;\n')
         and len(rows)==meta['rows']+2 and 31<=meta['rows']<=500000
         and type(meta['published']) is int and 0<=meta['published']<=meta['rows'],'DB_ROWS')
    count = {}
    for row in rows[1:-1]:
        match = re.match(rb'INSERT INTO \x60([a-z_0-9]+)\x60 \(',row)
        need(match and row.endswith(b');'),'ROW_SHAPE')
        name = match[1].decode()
        need(name in TABLES,'TABLE')
        count[name] = count.get(name,0)+1
    need(count.get('b2_trial_members')==30 and count.get('b2_trial_control')==1 and
         'b2_trial_file_cleanup' not in count,'PILOTS')
    raw = bounded(ledger,256)
    captured = re.fullmatch(rb'ATSTUDIO-B2-EXCLUSIONS-V1\n(PILOT:[0-9a-f]{64}) ([0-9a-f]{64})\n',raw)
    need(captured and digest(b'0'*64+b':'+captured[1])==captured[2].decode()==meta['seal_head'],'SEAL')
    return meta['seal_head']


def validate(rows):
    need(type(rows) is dict and 0<len(rows)<=50000,'COUNT')
    total = 0
    for key,row in rows.items():
        safe(key)
        need(any(key==k or key.startswith(k+'/') for k in DIRS),'UNAPPROVED')
        need(key in DIRS or key.rpartition('/')[0] in rows and rows[key.rpartition('/')[0]] is None,'PARENT')
        if row is not None:
            need(type(row) is list and len(row)==2 and type(row[0]) is int and row[0]>=0 and exact(row[1]),'ENTRY')
            total += row[0]
    need(total<=MAX and all(k in rows and rows[k] is None for k in DIRS),'ROOTS')
    def files(folder):
        return {k[len(folder)+1:]:v[1] for k,v in rows.items() if k.startswith(folder+'/') and v is not None}
    need(files('ddl')==DDL and set(files('db'))==DB and set(files('authority'))=={'exclusions.v1'},'GROUPS')
    assets = files('release/frontend')
    lines = ''.join(f'{assets[n]}  {n}\n' for n in sorted(assets)).encode()
    need(len(files('release'))==153 and files('release')['app.jar']==APP
         and len(assets)==152 and digest(lines)==UI,'RELEASE')
    need('.continuity-owner' in files('media/private') and
         len(files('media/private'))+len(files('media/public'))>=2,'MEDIA')
    return total


def catalog(roots,tick):
    need(set(roots)==DIRS,'DIRECTORIES')
    for folder in roots.values():
        directory(folder)
        need(sum(folder.is_relative_to(p) for p in roots.values())==1,'OVERLAP')
    rows,paths = {},{}
    total = 0
    def visit(path,key):
        nonlocal total
        safe(key)
        tick()
        need(len(rows)<50000,'COUNT')
        if stat.S_ISDIR(path.lstat().st_mode):
            directory(path)
            rows[key] = None
            for child in path.iterdir():
                visit(child,key+'/'+child.name)
        else:
            total += path.lstat().st_size
            need(total<=MAX,'SIZE')
            rows[key] = inspect(path,tick)
            paths[key] = path
    for key,folder in roots.items():
        visit(folder,key)
    validate(rows)
    marker = bounded(roots['media/private']/'.continuity-owner',2048)
    need(re.fullmatch(rb'/var/lib/atstudio-online-trial/[a-f0-9]{32}/continuity\n'
                      rb'/srv/atstudio-b2/public\n/srv/atstudio-b2/private\n',marker),'MARKER')
    seal = database(roots['db'],roots['authority']/'exclusions.v1')
    blob = encoded(rows)
    length = len(HEADER)+8+len(blob)+total
    need(len(blob)<=LIMIT and length<=MAX,'ARCHIVE_LIMIT')
    proof = dict(inventory=digest(blob),plain_bytes=length,
                 db=rows['db/bindings.json'][1],seal=seal,
                 ledger=rows['authority/exclusions.v1'][1],
                 media=digest(encoded({k:v for k,v in rows.items() if k.startswith('media/')})))
    return rows,paths,proof


def send(rows,paths,pipe,tick):
    raw = encoded(rows)
    frame = HEADER+struct.pack('>Q',len(raw))+raw
    need(pipe.write(frame)==len(frame),'HEADER_WRITE')
    for name in sorted(paths):
        need(inspect(paths[name],tick,pipe.write)==rows[name],'SOURCE_DRIFT')


def receive(pipe,target,approved,tick):
    need(pipe.read(len(HEADER))==HEADER,'ARCHIVE_HEADER')
    size, = struct.unpack('>Q',pipe.read(8))
    need(0<size<=LIMIT,'MANIFEST_LIMIT')
    blob = pipe.read(size)
    need(len(blob)==size and digest(blob)==approved['inventory'],'UNTRUSTED')
    rows = canonical(blob)
    total = validate(rows)+len(HEADER)+8+size
    need(total==approved['plain_bytes'] and total<=MAX,'LENGTH')
    target.mkdir(mode=0o700)
    (target/'media').mkdir(mode=0o700)
    for key,row in sorted(rows.items()):
        tick()
        path = target/key
        if row is None:
            path.mkdir(mode=0o700)
            continue
        h = hashlib.sha256()
        remaining = row[0]
        with path.open('xb') as output:
            while remaining:
                tick()
                part = pipe.read(min(CHUNK,remaining))
                need(part and output.write(part)==len(part),'RESTORE_SHORT')
                h.update(part)
                remaining -= len(part)
            output.flush()
            os.fsync(output.fileno())
        need(h.hexdigest()==row[1],'RESTORE_FILE')
    need(not pipe.read(1),'TRAILING')
    need(catalog({k:target/k for k in DIRS},tick)[2]==approved,'READBACK')
