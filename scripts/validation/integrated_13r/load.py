"""WI003. Never invoke directly. Imported by the isolated fixture only."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
import json, math, secrets, time
from hashlib import sha256

ID="ats-local-13r-20261220"
MODE="INTEGRATED "+ID
CAP="/api/utils/public-capabilities"
UPLOAD=b"Q"* (13*1024*1024)
Q="/api/questions"
ORDERS="/api/admin/payments/orders"
MEDIA="/api/tracks/1/stream"
PLANS="/api/subscriptions"
PROF="/api/users/me"
LOGIN="/api/auth/login"
LOGOUT="/api/auth/logout"
NATIVE="X-ATStudio-App-Mode"
STAMP="X-ATStudio-Sales-Mode"

def require(ok):
    if not ok:
        raise ValueError("trial contract")

def multi(count, payload):
    tag=secrets.token_hex(15)
    parts=[]
    def part(name,body):
        parts.append(b"--"+tag.encode()+b'\r\nContent-Disposition: form-data; name="'+name.encode()+b'"\r\n\r\n'+body+b'\r\n')
    for k,v in dict(title="Trial",content="Offline QA",category="OTHER",isPublic="false").items():
        part(k,v.encode())
    for i in range(count):
        part(f'attachments"; filename="synthetic-{i}.txt',payload)
    return b''.join(parts)+b"--"+tag.encode()+b"--\r\n", "multipart/form-data; boundary="+tag

COMPANY="/api/company-certifications/1/documents/1"
BLOB=b"document-fixture"*4096
def seed(root,sql):
    doc=root/"private/company-docs/2/test.bin"
    doc.parent.mkdir(parents=True)
    doc.write_bytes(BLOB)
    sql(f"""USE ats11b_sales;
    INSERT INTO company_certifications(id,user_id,document_path) VALUES (1,2,'company-docs/2');
    INSERT INTO company_certification_documents(id,certification_id,original_filename,stored_path,content_type,size_bytes)
      VALUES (1,1,'test.bin','company-docs/2/test.bin','application/octet-stream',{len(BLOB)});""")

def trial(root, login, sql, guard, proxy, boot):
    port=18084 if proxy else 18083
    marker=STAMP if proxy else NATIVE
    idx=(root/"web/index.html").read_bytes()
    stream=(root/"public/tracks/audio/stream.mp3").read_bytes()
    require(len(stream)>30000)
    auth={}
    deadline=time.monotonic()+120
    def request(path, status=200, role=None, data=None, mode=MODE, stamp=True, segment=None, large=False):
        require(time.monotonic()<deadline)
        conn=HTTPConnection("127.0.0.1",port,timeout=10)
        h={}
        if role:
            h["Authorization"]="Bearer "+auth[role]
        if segment:
            a,b=segment
            h["Range"]=f"bytes={a}-{b}"
        body=None
        if data is not None:
            if mode:
                h[NATIVE]=mode
            h["Origin"]=f"http://127.0.0.1:{port}"
            if isinstance(data,tuple):
                body,h["Content-Type"]=data
            else:
                body=json.dumps(data).encode()
                h["Content-Type"]="application/json"
        try:
            start=time.monotonic()
            conn.request("POST" if body is not None else "GET",path,body,h)
            r=conn.getresponse()
            if r.status!=status or r.getheader(marker)!=(MODE if stamp else None):
                print("HOLD contract",path,"expected",status,"got",r.status,"identity",r.getheader(marker)==MODE,flush=True)
                raise ValueError("HTTP")
            if proxy:
                require(r.getheader(NATIVE) is None and r.getheader("Set-Cookie") is None)
            limit=len(UPLOAD) if large else 65536
            payload=r.read(limit+1)
            require(len(payload)<=limit and time.monotonic()<deadline)
            cl=r.getheader("Content-Length")
            te=r.getheader("Transfer-Encoding")
            require((cl is not None and te is None and int(cl)==len(payload)) or
                    (cl is None and r.chunked) or (not payload and status==204))
            if segment:
                require(r.getheader("Content-Range")==f"bytes {a}-{b}/{len(stream)}"
                        and payload==stream[a:b+1] and r.getheader("Content-Type")=="audio/mpeg")
            if not stamp:
                require(not payload or (b"<center>nginx</center>" in payload and len(payload)<512))
            return payload,round(1000*(time.monotonic()-start),2)
        finally:
            conn.close()
    def row(*args,**kwargs):
        return json.loads(request(*args,**kwargs)[0])["data"]
    guard()
    if proxy:
        require(request("/login")[0]==idx)
        for version in ("INTEGRATED retired",None):
            request(LOGIN,403,data={},mode=version,stamp=False)
        request("/uploads/tracks/audio/source.wav",404,stamp=False)
    caps=row(CAP)["sales"]
    require(caps["phase"]=="INTEGRATED" and caps["releaseId"]==ID and caps["environment"]=="TEST"
            and all(caps[k] is False for k in ("signupEnabled","downloadsEnabled","checkoutEnabled")))
    for role,uid in (("USER",2),("ADMIN",1)):
        email=role.lower()+"@example.invalid"
        auth[role]=row(LOGIN,data={"email":email,"password":login})["accessToken"]
        profile=row(PROF,role=role)
        require(profile["id"]==uid and profile["role"]==role and profile["email"]==email and profile["isVerified"] is True)
        if proxy:
            request("/api/tracks/1/download",404,role,stamp=False)
    require(auth["USER"]!=auth["ADMIN"])
    denied=json.loads(request(ORDERS,403,"USER")[0])
    require(denied["status"]==403 and "dataList" not in denied)
    print("TEST identity roles and access",boot,"proxy",proxy,flush=True)
    def db(query):
        return sql("USE ats11b_sales; "+query)
    if boot==1:
        require(db("SELECT COUNT(*) FROM questions")=="0")
        request(Q,413,"USER",multi(6,b"reject"))
        require(db("SELECT COUNT(*) FROM questions")=="0")
        print("TEST six attachments refused",flush=True)
        data=multi(1,UPLOAD)
        guard()
        def wave(i):
            if i==0:
                posted=row(Q,201,"USER",data)
                require(posted["id"]==1 and posted["attachments"]==[{"id":1,"originalName":"synthetic-0.txt","fileSize":len(UPLOAD)}])
            else:
                request(ORDERS if i==1 else PLANS,role="ADMIN" if i==1 else "USER")
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(wave,range(3)))
        print("TEST simultaneous member upload and two reads",len(data[0]),flush=True)
        other=row(Q,201,"ADMIN",multi(1,b"private fixture"))
        require(other["id"]==2 and other["attachments"][0]["id"]==2)
    guard()
    require(db("SELECT COUNT(*) FROM questions")=="2" and db("SELECT COUNT(*) FROM question_attachments")=="2")
    request(Q+"/1/attachments/1",401)
    request(Q+"/2/attachments/2",403,"USER")
    request(COMPANY,401)
    request(COMPANY,403,"USER")
    require(request(COMPANY,200,"ADMIN",large=True)[0]==BLOB)
    require(db("SELECT COUNT(*) FROM company_certification_audit_logs WHERE action='DOCUMENT_ACCESS_GRANTED' AND actor_user_id=1 AND document_id=1")==str(boot))
    print("TEST private attachment non-owner denied and company document transfer audit",boot,flush=True)
    path=Q+"/1/attachments/1"
    require(request(path,200,"ADMIN" if boot==1 else "USER",large=True)[0]==UPLOAD)
    print("TEST exact attachment",boot,len(UPLOAD),flush=True)
    if boot==1:
        segments=[(0,15999),(len(stream)//2,len(stream)//2+7999),(len(stream)-8000,len(stream)-1)]
        def task(i):
            j=i%6
            route=(PLANS,ORDERS,MEDIA,PLANS+"/admin","/api/tracks?keyword=Demo",Q+"/1")[j]
            admin=j in [1,3,5]
            body,ms=request(route,206 if j==2 else 200,"ADMIN" if admin else "USER",
                            segment=segments[(i//6)%3] if j==2 else None)
            require(ms<5000)
            if j in (0,3):
                plans=json.loads(body)["dataList"]
                require(len(plans)==6 and any(r["id"]==1 and r["priceMonthly"]==9900 for r in plans))
            if j==1:
                require(json.loads(body)["dataList"]==[])
            if j==4:
                require([(d["id"],d["title"]) for d in json.loads(body)["dataList"]]==[(1,"Demo")])
            if j==5:
                require(json.loads(body)["data"]["attachments"][0]["fileSize"]==len(UPLOAD))
            return ms,len(body)
        for rounds,pacing in [(12,.125),(60,1.0)]:
            stats=[]
            start=time.monotonic()
            with ThreadPoolExecutor(6) as pool:
                for i in range(rounds):
                    before=time.monotonic()
                    guard()
                    stats.extend(pool.map(task,range(i*6,i*6+6)))
                    time.sleep(max(0,pacing-(time.monotonic()-before)))
            times=sorted(x[0] for x in stats)
            print("TEST mixed GETs",len(times),"bytes",sum(x[1] for x in stats),"p50 p95 max ms",times[len(times)//2-1],times[math.ceil(.95*len(times))-1],times[-1],"wall s",round(time.monotonic()-start,3),flush=True)
    guard()
    for role in auth:
        request(LOGOUT,204,role,{})
    require(db("SELECT COUNT(*) FROM users WHERE refresh_token IS NOT NULL")=="0")
    require(db("SELECT (SELECT COUNT(*) FROM payment_orders)+(SELECT COUNT(*) FROM subscription_payments)+(SELECT COUNT(*) FROM billing_agreements)+(SELECT COUNT(*) FROM storage_mutations WHERE state<>'DONE')")=="0")
    print("TEST logout empty finance and no pending storage",boot,flush=True)

def hold(proxy):
    for path,code in [(CAP,200),(ORDERS,503)]:
        conn=HTTPConnection("127.0.0.1",18084 if proxy else 18083,timeout=8)
        try:
            conn.request("GET",path)
            r=conn.getresponse()
            require(r.status==code and not r.getheader(STAMP) and not r.getheader(NATIVE))
            raw=r.read(65537)
            if code==200:
                sales=json.loads(raw)["data"]["sales"]
                require(sales["phase"]=="HOLD" and sales["releaseId"]==ID and sales["checkoutEnabled"] is False)
            else:
                require(not raw)
        finally:
            conn.close()
    print("TEST HOLD mode mismatch unstamped and orders 503",flush=True)
