"""WI056. Synthetic unprivileged tests. Does not start the app or the worker."""
import ast
import copy
import hashlib
from io import BytesIO
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import build_056 as builder
import release_046 as release
import runtime


def box(letter):
    return '/var/lib/atstudio-online-trial/'+letter*32+'/mailbox'


def render():
    return builder.render(box('b'),box('a'))


def launcher():
    module = types.ModuleType('synthetic')
    exec(compile(render()['launch_056.py'],'launch_056.py','exec'),module.__dict__)
    # The target is Linux. Do not treat drive-relative fixture paths as Windows roots.
    for name in ('PUBLIC','PRIVATE','OLD_BRIDGE','BRIDGE'):
        setattr(module,name,PurePosixPath(getattr(module,name).as_posix()))
    module.Path = PurePosixPath
    return module


class Bridge(unittest.TestCase):
    def test_inputs(self):
        for bad in (box('b'),box('A'),box('x'),box('a')+'\n',box('a')+'/extra','',box('c')[:-1]):
            with self.assertRaises(ValueError):
                builder.render(box('b'),bad)
        for key in builder.PINS:
            with patch.dict(builder.PINS,{key:'0'*64}),self.assertRaises(ValueError):
                render()

    def test_immutable(self):
        products = render()
        self.assertEqual(products,render())
        code = products['launch_056.py'].decode()
        original = builder.checked('launch_052.py')
        for name in ('credential','credential_mode','configuration','pair','trusted'):
            def lookup(src):
                return ast.dump(next(f for f in ast.parse(src).body if getattr(f,'name',None)==name))
            self.assertEqual(lookup(original),lookup(code))
        with tempfile.TemporaryDirectory(dir=release.BUILD/'WI-20261213-ATS-056') as work:
            exec(compile(code,'launch_056.py','exec'),{'__name__':'dry'})
            self.assertEqual(list(Path(work).iterdir()),[])

    def test_standalone(self):
        text = render()['atstudio.service'].decode()
        self.assertNotIn('atstudio-db.service',text)
        self.assertNotIn('PartOf=',text)
        self.assertNotIn('BindsTo=',text)
        for item in ('Requires=atstudio-b2-db.service','After=atstudio-b2-db.service',
                     'RuntimeMaxSec=infinity','CPUQuota=100%','MemoryMax=3221225472',
                     'CapabilityBoundingSet=','StandardOutput=null','StandardError=null',
                     'ProtectSystem=strict','NoNewPrivileges=yes'):
            self.assertIn(item,text.splitlines())
        actual = [path for line in text.splitlines() if line.startswith('ReadWritePaths=')
                  for path in line.split('=',1)[1].split()]
        self.assertEqual(actual,['/srv/atstudio-b2/public','/srv/atstudio-b2/private',
                                 runtime.LEDGER,box('a'),box('a')[:-7]+'continuity'])

    def fixture(self):
        tab = launcher()
        ctx = dict(bridge=box('a'),continuity=box('a')[:-7]+'continuity')
        argv = runtime.launch_args(**ctx)
        old = {k:[1,i] for i,k in enumerate(('public','private','mailbox','continuity'),1)}
        new = {k:[1,i] for i,k in enumerate((*old,'ledger'),11)}
        table = dict(b1=old,b2=new)
        def fake(path,directory):
            return new.get(path.name if directory else 'ledger')
        with patch.object(tab,'protected_tree'),patch.object(tab,'owned',side_effect=fake), \
                patch.object(tab,'exact_file'),patch.object(tab.os,'access',return_value=False), \
                patch.object(tab.os,'listdir',return_value=[]):
            modified = tab.storage_command(argv,ctx,table,runtime.LEDGER)
            for bad in (tuple(argv)+('--app.storage.private-path=/tmp',),argv[:-3]):
                with self.assertRaises(ValueError):
                    tab.storage_command(bad,ctx,table,runtime.LEDGER)
            for value in ([1,1],[1,11],[1,99],[0,1],[True,9]):
                changed = copy.deepcopy(table)
                changed['b2']['private'] = value
                with self.assertRaises(ValueError):
                    tab.storage_command(argv,ctx,changed,runtime.LEDGER)
        return modified

    def test_new_paths(self):
        args = self.fixture()
        self.assertTrue(all('/srv/atstudio/' not in a for a in args))
        self.assertIn('--app.storage.public-path=/srv/atstudio-b2/public',args)
        self.assertIn('--app.storage.private-path=/srv/atstudio-b2/private',args)

    def test_daily(self):
        archive = release.checked(release.OUT/release.DAILY,
                                  '7778122bfbbadc9f9953737a5bdb029f7d9fe4c78427f0463c34fb62c7f4acf6')
        with ZipFile(BytesIO(archive)) as package:
            text = package.read('b2_observe.py').decode()
        tree = ast.parse(text)
        keep = [n for n in tree.body if isinstance(n,ast.FunctionDef) and
                n.name in ('mode_properties','check_continuity') or isinstance(n,ast.Assign)
                and getattr(n.targets[0],'id','')=='B2_MODE']
        binding = [n for n in ast.walk(tree) if isinstance(n,ast.Assign) and
                   getattr(n.targets[0],'id','')=='binding' and 'public_root' in ast.unparse(n)]
        self.assertEqual(len(binding),1)
        tab = launcher()
        ns = dict(require=lambda ok,reason:builder.need(ok),Path=Path,
                  protocol=types.SimpleNamespace(digest=release.sha),
                  restore=types.SimpleNamespace(bounded_read=lambda p,n:tab.empty_bytes()),
                  continuity=tab.BRIDGE.as_posix()+'/continuity',
                  config=dict(public_root=tab.PUBLIC.as_posix(),private_root=tab.PRIVATE.as_posix()))
        exec(compile(ast.Module(keep+binding,type_ignores=[]),'observer-contract','exec'),ns)
        props = ns['mode_properties'](self.fixture())
        self.assertEqual(ns['binding'].encode(),tab.binding_bytes())
        self.assertEqual(props['app.storage.public-path'],ns['config']['public_root'])
        self.assertEqual(props['app.storage.private-path'],ns['config']['private_root'])
        self.assertTrue(ns['check_continuity'](ns['continuity']))
        ns['restore'].bounded_read = lambda p,n:b'invalid'
        with self.assertRaises(ValueError):
            ns['check_continuity'](ns['continuity'])

    def test_guard(self):
        prefix = 'com/atstudio/atstudio/service/storage/'
        source = r'''package com.atstudio.atstudio.service.storage;
import java.nio.file.*;
public class GuardFixture {
 public static void main(String[] args) throws Exception {
    Path root=Path.of(".").toAbsolutePath().normalize(), dir=root.resolve("continuity");
    Path pub=root.resolve("public"), priv=root.resolve("private"), marker=priv.resolve(".continuity-owner");
    String expected=dir+"\n"+pub+"\n"+priv+"\n";
    try (var guard=new StorageContinuityGuard(dir.toString())) {
        Files.writeString(marker, "previous\npublic\nprivate\n", StandardOpenOption.CREATE_NEW);
        boolean refused=false;
        try {guard.bindRoots(pub,priv);} catch (IllegalStateException expectedFailure){refused=true;}
        if (!refused || !Files.readString(marker).startsWith("previous")) throw new AssertionError();
        Files.writeString(marker, expected);
        guard.bindRoots(pub,priv);
        if (!Files.readString(marker).equals(expected)) throw new AssertionError();
    }
 }
}'''
        with tempfile.TemporaryDirectory(dir=release.BUILD/'WI-20261213-ATS-056') as work:
            tmp = Path(work)
            (tmp/prefix).mkdir(parents=True)
            for leaf in ('continuity','public','private','scratch'):
                (tmp/leaf).mkdir()
            (tmp/'continuity/capture.state').write_bytes(launcher().empty_bytes())
            with ZipFile(BytesIO(release.read(release.APP))) as jar:
                for n in jar.namelist():
                    if n.startswith('BOOT-INF/classes/'+prefix) and n.endswith('.class') and \
                            Path(n).name.startswith(('StorageRoot','StorageContinuityGuard')):
                        (tmp/prefix/Path(n).name).write_bytes(jar.read(n))
            (tmp/'GuardFixture.java').write_text(source,encoding='utf-8')
            env = {k:os.environ[k] for k in ('SystemRoot','PATH','ProgramFiles','PATHEXT') if k in os.environ}
            env.update(TEMP=str(tmp/'scratch'),TMP=str(tmp/'scratch'))
            jdk = Path(env['ProgramFiles'])/'Java/jdk-17/bin'
            for command in ([jdk/'javac.exe','-J-XX:-UsePerfData','-proc:none','--release','17',
                             '-encoding','UTF-8','-cp','.','-d','.','GuardFixture.java'],
                            [jdk/'java.exe','-XX:-UsePerfData','-Xmx96m','-cp','.',
                             prefix.replace('/','.')+'GuardFixture']):
                proc = subprocess.run(command,env=env,cwd=tmp,capture_output=True,timeout=30)
                self.assertEqual(proc.returncode,0,proc.stderr[:512])
            self.assertEqual(list((tmp/'scratch').iterdir()),[])
        self.assertFalse(tmp.exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
