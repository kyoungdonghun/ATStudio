"""WI056. Pure renderer for a full B2 unit and launcher. Does not install or start them."""
from pathlib import Path
import hashlib
import re
import stat

HERE = Path(__file__).resolve().parent
PINS = {
    'launch_052.py':'fcdb399f9122c8e6bb70850285a61fd73ddc6517e0d249237c0e021aef93a95e',
    'atstudio-b2-056.service.in':'8140266fa820b2d7f7a36cd456758b303320c8225400600c4e06477e0584a255',
    'storage_056.py.in':'8aeb38013ce23d3646b473772bd58a0fcdf922a9ae39357091fad6a1c4a28f32',
}


def need(ok):
    if not ok:
        raise ValueError('WI056_HOLD')


def checked(name):
    path = HERE/name
    s = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISREG(s.st_mode) and s.st_nlink == 1)
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == PINS[name])
    return raw.decode('utf8')


def once(source, old, new):
    need(source.count(old)==1)
    return source.replace(old,new)


def render(previous_mailbox, approved_mailbox):
    def nonce(value):
        match = re.fullmatch('/var/lib/atstudio-online-trial/([a-f0-9]{32})/mailbox',value)
        need(match is not None)
        return match[1]
    old,new = map(nonce,(previous_mailbox,approved_mailbox))
    need(old!=new)
    def bind(template):
        return template.replace('@B1@',old).replace('@B2@',new)
    unit = bind(checked('atstudio-b2-056.service.in'))
    wrapper = once(checked('launch_052.py'),"ROOT/'launch_052.py'","ROOT/'launch_056.py'")
    wrapper = once(wrapper,'\ndef main():','\n'+bind(checked('storage_056.py.in'))+'\n\ndef main():')
    original = '    argv, child = configuration(os.environ,context,credential(),runtime,policy,app_sha)'
    wrapper = once(wrapper,original,"    identities = context.pop('storage')\n" + original
                   + "\n    argv = storage_command(argv,context,identities,runtime.LEDGER)")
    compile(wrapper,'launch_056.py','exec')
    return {'atstudio.service':unit.encode(),'launch_056.py':wrapper.encode()}
