"""Read-only comparison of the local pricing build and the relay's served files."""
import argparse
import hashlib
import json
import re
from io import BytesIO
from zipfile import ZipFile

PREFIX = 'BOOT-INF/classes/'
BUILD = 'build/sales-journey18-java'
CLASS_DIR = 'classes/java/main'
ADDED = {'DELETE /api/user-subscriptions/me', 'POST /api/user-subscriptions/me/reactivate'}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def aggregate(files):
    return sha(''.join(f'{sha(files[key])}  {key}\n' for key in sorted(files)).encode())


def match(label, expected, actual):
    missing = expected.keys() - actual.keys()
    extra = actual.keys() - expected.keys()
    changed = {k for k in expected.keys() & actual.keys() if expected[k] != actual[k]}
    if missing or extra or changed:
        raise ValueError(f'{label} missing={sorted(missing)} extra={sorted(extra)} changed={sorted(changed)}')


def check_archive(raw, classes, resources):
    with ZipFile(BytesIO(raw)) as jar:
        names = jar.namelist()
        if len(names) != len(set(names)):
            raise ValueError('duplicate JAR entries')
        if not classes:
            raise ValueError(f'no compiled classes in {BUILD}/{CLASS_DIR}. '
                             'Run -PsalesRelease=true compileJava with ATS_SALES_RELEASE_ID=ats-local-18-20261220')
        start = b'Start-Class: com.atstudio.atstudio.config.SalesRelease'
        if start not in jar.read('META-INF/MANIFEST.MF').splitlines():
            raise ValueError('wrong application')
        entries = {n[len(PREFIX):]: jar.read(n) for n in names
                   if n.startswith(PREFIX) and not n.endswith('/')}
        match('classes', classes, {k: v for k, v in entries.items() if k.endswith('.class')})
        match('resources', resources, {k: v for k, v in entries.items()
                                       if k.endswith(('.sql', '-routes.txt')) or k.startswith('atstudio-')})


def inventory(text, routes):
    rows = re.findall(r'^\| `([A-Z]+ /api/[^`]+)` \| [^|]+ \| ([HIJP]) \|', text, re.M)
    old = {path for path, code in rows if code != 'H'}
    if len(rows) != 171 or len(dict(rows)) != 171 or len(old) != 130:
        raise ValueError('unexpected WI-101 inventory')
    if not ADDED <= dict(rows).keys() - old or len(routes) != len(set(routes)) or set(routes) != old | ADDED:
        raise ValueError('unexpected pricing route delta')
    return dict(total=len(rows), previous=len(old), allowed=len(routes),
                held=len(rows)-len(routes), added=sorted(ADDED))


def check(relay):
    if not relay.PRICING or relay.ID != relay.lab_api.RELEASE18:
        raise ValueError('set ATS_STOREFRONT_PRICING=18')
    root = relay.lab_api.ROOT
    build = root/BUILD
    jar, = (build/'libs').glob('*-sales-release.jar')
    raw = jar.read_bytes()
    folder = build/CLASS_DIR
    classes = {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob('*.class')}
    sql = {name: (root/'src'/source/'resources'/name).read_bytes()
           for source, names in [('main', ['schema.sql', 'seed.sql']),
                                 ('salesCandidate', ['sales-order-evidence.sql',
                                                     'sales-license-evidence.sql', 'sales-refund.sql'])]
           for name in names}
    source = root/'src/salesRelease/resources'
    manifest = (source/'pricing-routes.txt').read_bytes()
    check_archive(raw, classes, {**sql, 'pricing-routes.txt': manifest,
                                 'atstudio-sales-release': (source/'atstudio-sales-release').read_bytes(),
                                 'atstudio-sales-release-id': relay.ID.encode()})
    relay.routes()
    web = {url: data for url, (_, data) in relay.assets().items()}
    if relay.MANIFEST.read_bytes() != manifest:
        raise ValueError('manifest changed during check')
    baseline = root/'deliverables/agent/WI-20261220-ATS-101-evidence-pack.md'
    routes = inventory(baseline.read_text(encoding='utf8'), manifest.decode('ascii').splitlines())
    return dict(release=relay.ID, classes=len(classes), served=len(web), routes=routes,
                jar_sha256=sha(raw), web_sha256=aggregate(web), sql_sha256=aggregate(sql),
                manifest_sha256=sha(manifest.replace(b'\r\n', b'\n')))


def verify(report, pins):
    for key, digest in pins.items():
        if digest is not None and report[key] != digest:
            raise ValueError(f'{key} drift')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('jar', 'web', 'manifest', 'sql'):
        parser.add_argument(f'--{name}-sha256')
    pins = vars(parser.parse_args())
    import sales_storefront_relay
    report = check(sales_storefront_relay)
    verify(report, pins)
    print(json.dumps(report, indent=2))
