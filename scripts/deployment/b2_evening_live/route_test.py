"""Synthetic Windows wire, PC signature interop, renderer and request failures."""
from io import BytesIO
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import route as r
import route_handler as h
import pc_monitor as pc

SSL = Path(r'C:\Program Files\Git\usr\bin\openssl.exe')
PIN = '21c43808ddc48b9b2133ed4fe9f4f90d77305568ef3bb8291dd05d271e29a54b'


def openssl(key,data,sig):
    h.need(r.sha(SSL.read_bytes())==PIN)
    with tempfile.TemporaryDirectory() as d:
        files = [Path(d)/k for k in ('key','data','sig')]
        for path,raw in zip(files,(key,data,sig)):
            path.write_bytes(raw)
        result = subprocess.run([SSL,'pkeyutl','-verify','-pubin','-rawin','-keyform','DER',
                                 '-inkey','key','-in','data','-sigfile','sig'],
                                cwd=d,capture_output=True,timeout=5)
        h.need(result.returncode==0)


class Wire(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pair = pc.java_run('generate',b'')
        cls.auth = pc.validate(dict(policy=pc.POLICY,ticket=pair[:44].hex(),password=secrets.token_urlsafe(32),
                                    status=secrets.token_hex(32),receipt=secrets.token_hex(32)))
        cls.day = pc.DAYS[0]
        cls.now = pc.timestamp(cls.day,22,53)
        data = dict(policy=pc.POLICY,kind='ticket',nonce='b'*64,head='a'*64,day=cls.day,at=cls.now)
        cls.raw = pc.canonical(dict(data=data,signature=pc.java_run('ticket',pair+pc.canonical(data)).hex()))

    def request(self,name,nonce=None,body=None,extra='',instant=None,method=None):
        verb = method or ('PUT' if body else 'GET')
        headers = (f'{verb} {pc.PREFIX}{name} HTTP/1.0\r\nHost: atmusic.co.kr\r\nConnection: close\r\n'
                   f'Authorization: {pc.Channel(self.auth).authorization}\r\n{extra}')
        if nonce:
            headers += 'X-AT-Nonce: '+nonce+'\r\n'
        if body:
            headers += f'Content-Length: {len(body)}\r\nContent-Type: application/json\r\n'
        with patch.object(h,'head',return_value='a'*64):
            return h.handle(BytesIO((headers+'\r\n').encode()+ (body or b'')),self.auth,lambda:instant or self.now)

    def test_authentication(self):
        self.assertEqual(h.auth(pc.canonical(self.auth)),self.auth)
        for item in (self.auth|dict(policy='other'),self.auth|dict(receipt=self.auth['status']),
                     self.auth|dict(ticket='a'*88),self.auth|dict(secret=0)):
            self.assertRaises(h.Hold,h.auth,pc.canonical(item))

    def test_install_probe(self):
        self.assertEqual(h.DAYS,pc.DAYS)
        report = pc.current(self.auth,self.request,self.day,lambda:self.now)
        self.assertEqual(report['head'],'a'*64)

    def test_headers(self):
        for kwargs in [dict(name='probe?x=1'),dict(name='probe',extra='Authorization: x\r\n'),
                       dict(name='status'),dict(name='ticket'),dict(name='probe',method='POST'),
                       dict(name='ticket',body=b'x'*4097),dict(name='probe',extra='Transfer-Encoding: chunked\r\n')]:
            with self.subTest(kwargs=list(kwargs)):
                self.assertRaises(h.Hold,self.request,**kwargs)

    def test_ledger(self):
        token = b'PILOT:'+b'a'*64
        digest = r.sha(b'0'*64+b':'+token).encode()
        raw = b'ATSTUDIO-B2-EXCLUSIONS-V1\n'+token+b' '+digest+b'\n'
        with patch.object(h,'private',return_value=raw):
            self.assertEqual(h.head(),r.sha(raw))
        for data in (raw.rstrip(),raw+b'CLOSE\n',raw.replace(digest,b'e'*64)):
            with patch.object(h,'private',return_value=data):
                self.assertRaises(h.Hold,h.head)

    def test_verifier_interop(self):
        with patch.object(h,'verify',openssl):
            r.crypto(h)
        packet = pc.decode(self.raw)
        key = bytes.fromhex(self.auth['ticket'])
        sig = bytes.fromhex(packet['signature'])
        openssl(key,h.canonical(packet['data']),sig)
        self.assertRaises(h.Hold,openssl,key,h.canonical(packet['data']|dict(kind='status')),sig)

    def test_time_and_signature(self):
        for at in (self.now-6,self.now+30,pc.timestamp(self.day,23,0),pc.timestamp(self.day,22,50)):
            self.assertRaises(h.Hold,self.request,'ticket',body=self.raw,instant=at)
        with patch.object(h,'verify',openssl):
            self.assertRaises(h.Hold,self.request,'ticket',body=self.raw.replace(b'b'*64,b'd'*64))

    def test_exclusive_write(self):
        with tempfile.TemporaryDirectory() as temp:
            store = Path(temp)
            (store/'tickets').mkdir()
            real_open = h.os.open
            def temporary(path,flags,*args,**kwargs):
                if Path(path)==store/'tickets':
                    return 999999
                return real_open(path,flags,*args,**kwargs)
            with patch.object(h,'verify',openssl),patch.object(h,'STORE',store), \
                 patch.object(h,'private',side_effect=lambda p:p.read_bytes()), \
                 patch.object(h.os,'O_DIRECTORY',0,create=True),patch.object(h.os,'O_NOFOLLOW',0,create=True), \
                 patch.object(h.os,'open',side_effect=temporary),patch.object(h.os,'close'),patch.object(h.os,'fsync'):
                self.assertEqual(self.request('ticket',body=self.raw),(201,self.raw))
                self.assertRaises(FileExistsError,self.request,'ticket',body=self.raw)
                self.assertEqual((store/'tickets'/(self.day+'.json')).read_bytes(),self.raw)

    def test_receipt(self):
        data = dict(policy=h.POLICY,kind='receipt',head='a'*64,ticket=r.sha(self.raw),day=self.day,
                    at=pc.timestamp(self.day,23,4),point='e'*64,bytes=123,outcome='OK')
        packet = h.canonical(dict(data=data,mac=pc.mac(data,self.auth)))
        now = pc.timestamp(self.day,23,35)
        with patch.object(h,'private',return_value=packet):
            self.assertEqual(self.request(self.day+'.json',instant=now),(200,packet))
            self.assertEqual(self.request(self.day+'.json'),(404,b''))
            self.assertRaises(h.Hold,self.request,pc.DAYS[1]+'.json',instant=now+86400)
        with patch.object(h,'private',return_value=packet.replace(b'123,',b'124,')):
            self.assertRaises(h.Hold,self.request,self.day+'.json',instant=now)

    def test_protected_nginx_delta(self):
        site = (''.join(f'    location = {r.PREVIOUS}{name} {{\n        allow 8.8.8.8;\n    }}\n'
                        for name in ('probe',*range(7)))+'    location / { return 404; }\n').encode()
        with patch.object(r,'OLD',r.sha(site)):
            new = r.render(site,h)
            self.assertTrue(new.endswith(site))
            self.assertEqual(new.count(h.PREFIX.encode()),10)
            self.assertEqual(new.count(b'limit_except PUT'),1)
            self.assertEqual(new.count(b'proxy_pass http://unix:'),10)
            self.assertEqual(new.count(b'deny all;'),20)
            self.assertEqual(new.count(b'private, no-store'),10)
            self.assertRaises(r.Hold,r.render,new,h)
        self.assertRaises(r.Hold,r.units,'root')
        self.assertRaises(r.Hold,r.units,'www\nadditional')


if __name__=='__main__':
    unittest.main()
