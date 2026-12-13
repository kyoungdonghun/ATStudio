"""Offline WI080 receiver. READ-ONLY object transport, no CLI, database import, service or reopen.
An external operator must authenticate the held WI070 anchor and WI081 daily result first.
The result is a QUARANTINE ONLY, including personal data. A fresh independent exclusion
witness, replay of every subsequent exclusion and validation are prerequisites to reopening.
"""
import datetime as dt
import os
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'b2_cutover_host')]
import server_worker as w
p=w.p


def receive(store,verified,anchor,base):
    """Return a verified isolated raw delta. No writes to remote storage."""
    day=verified['day']
    p.need(day in w.DAYS and verified['policy']==w.POLICY and verified['kind']=='receipt' and
           verified['outcome']=='OK' and 0<verified['bytes']<=w.CAP and
           p.exact(verified['ticket'])!=w.ZERO and p.exact(verified['point'])!=w.ZERO,'RESULT')
    prefix=w.DAILY+day+'/'
    rows=store.rows()
    store.protect(rows)
    key=prefix+'verified.json'
    store.object_acl(key,True)
    p.need(0<rows[key][0]<=8388608,'PROOF_BOUND')
    raw=w.get(store,key,rows[key][0],verified['point'])
    proof=p.canonical(raw)
    index=proof['index']
    p.need(proof['version']=='B2-DAY-1' and proof['day']==day and proof['base']==p.exact(anchor) and
           proof['review']==(dt.date.fromisoformat(day)+dt.timedelta(days=30)).isoformat() and
           proof['ticket']==verified['ticket'] and proof['head']==p.exact(verified['head']) and
           proof['bytes']==w.local.inventory(index,proof['snapshot'])==verified['bytes']-len(raw) and
           {k:v[0] for k,v in rows.items() if k.startswith(prefix)}==
           {key:len(raw),**{prefix+k:v[0] for k,v in index.items()}},'POINT')
    ctx=store.ctx
    p.need(shutil.disk_usage(ctx.work).free>proof['bytes']+w.CAP+2*1024**3,'QUARANTINE_SPACE')
    repo=ctx.work/'receiver'
    repo.mkdir(mode=0o700)
    (repo/'locks').mkdir(mode=0o700)
    for name,(size,digest) in index.items():
        key=prefix+w.local.item(name)
        store.object_acl(key,name=='config')
        out=repo/name
        out.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        with out.open('xb') as file:
            p.need(file.write(w.get(store,key,size,digest))==size,'RECEIVE')
    target=ctx.work/'delta'
    w.restore(ctx,proof,base,repo,target)
    p.need(store.rows()==rows,'READBACK_DRIFT')
    store.protect(rows)
    return target,proof


def assemble(initial,delta,output,proof,base,tick):
    """Create a fresh media tree, SQL and exclusions. No broad copy, in-place patch or deleted leftovers."""
    for folder in (initial,delta,output.parent):
        p.directory(folder)
    paths=(initial,delta,output)
    p.need(not os.path.lexists(output) and output.is_absolute() and '..' not in output.parts and
           all(sum(k.is_relative_to(o) for o in paths)==1 for k in paths),'QUARANTINE')
    raw=p.bounded(delta/'manifest.json',16*1024**2)
    p.need(p.digest(raw)==proof['manifest'],'PROOF')
    doc=p.canonical(raw)
    p.need(doc==w.metadata(proof['day'],proof['base'],proof['head'],base,doc['files'],doc['delta']),'MANIFEST')
    entries={'media/'+k:v for k,v in doc['files'].items()}|doc['delta']
    p.need(shutil.disk_usage(output.parent).free>=sum(pair[0] for pair in entries.values())+2*1024**3,'SPACE')
    output.mkdir(mode=0o700)
    for folder in ('public','private'):
        (output/'media'/folder).mkdir(mode=0o700,parents=True)
    for name,pair in sorted(entries.items()):
        p.safe(name)
        source=(delta if name in doc['delta'] else initial)/name
        p.directory(source.parent)
        target=output/name
        target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        p.directory(target.parent)
        with target.open('xb') as out:
            p.need(p.inspect(source,tick,out.write)==pair,'QUARANTINE_INPUT')
            out.flush()
            os.fsync(out.fileno())
        p.need(p.inspect(target,tick)==pair,'QUARANTINE_OUTPUT')
    return len(entries)


def quarantine(base_store,day_store,initial,anchor,verified,output):
    """Use two fresh operator-owned private workspaces and an unused absolute output path."""
    p.need(base_store.bucket==day_store.bucket and base_store.rid==day_store.rid and
           base_store.ctx.work!=day_store.ctx.work,'REPOSITORY')
    root=base_store.readback(initial,anchor)
    catalog,_,audit=p.catalog({name:root/name for name in p.DIRS},base_store.ctx.tick)
    p.need(audit==initial['proof'],'BASE')
    base={k[len('media/'):]:v for k,v in catalog.items() if k.startswith('media/') and v is not None}
    delta,proof=receive(day_store,verified,anchor,base)
    total=assemble(root,delta,output,proof,base,day_store.ctx.tick)
    ledger=p.bounded(output/'exclusions.v1',w.backup.LEDGER_MAX)
    p.need(w.sha(ledger)==verified['head'] and ledger.startswith((root/'authority/exclusions.v1').read_bytes())
           and len(w.backup.ledger_head(ledger)[1])+1==len(proof['history']),'LEDGER')
    model=w.backup.restore.sql_model(p.bounded(output/'database.sql',w.backup.restore.MAX_SQL),
                                     w.SCHEMA,sorted(p.TABLES))
    return {'stage':'QUARANTINE_ONLY','entries':total,'tables':len(model['rows'])}
