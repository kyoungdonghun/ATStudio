"""WI041 addendum. Extend only the pinned WI005 renderer with two read-only locations."""
import hashlib
from pathlib import Path
import sys


BASE = '5d79f70959ee426f14af63af2496af13a720d46938031da957a06e53326fec18'
HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / 'build/WI-20261213-ATS-041'
PUBLIC = '/opt/atstudio/releases/20261212-b2-test-policy/public-policy/'
ROUTES = {'/trial/privacy': 'privacy.html', '/trial/terms': 'terms.html'}
FALLBACK = '    location / { return 404; }\n'


def additions():
    blocks = []
    for path, name in ROUTES.items():
        blocks.append(f'''    location = {path} {{
        limit_except GET {{ deny all; }}
        alias {PUBLIC}{name};
        default_type text/html;
        charset utf-8;
        add_header Cache-Control "private, no-store" always;
        add_header X-Content-Type-Options nosniff always;
        add_header Referrer-Policy no-referrer always;
        add_header X-Frame-Options DENY always;
        add_header Content-Security-Policy "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'" always;
    }}
''')
    return ''.join(blocks)


def extend(data):
    """Splice into the original renderer once. Keep the three source pins."""
    if hashlib.sha256(data).hexdigest() != BASE:
        raise ValueError('BASE_RENDERER_DRIFT')
    source = data.decode('utf8')
    anchor = '    return result + "    location / { return 404; }\\n"\n'
    if source.count(anchor) != 1 or 'location = /trial/' in source:
        raise ValueError('BASE_RENDERER_SHAPE')
    candidate = source.replace(anchor, '    return result + ' + repr(additions() + FALLBACK) + '\n')
    compile(candidate, 'render_with_policy_v2.py', 'exec')
    return candidate.encode('utf8')


def main():
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
            and not sys.flags.optimize and sys.argv[1:] in ([], ['--check'])):
        raise ValueError('OPTIONS')
    source = OUT / 'render_v2.py'
    target = OUT / 'render_with_policy_v2.py'
    if source.resolve(strict=True) != source or source.lstat().st_nlink != 1:
        raise ValueError('INPUT')
    candidate = extend(source.read_bytes())
    if not sys.argv[1:] and not target.exists():
        with target.open('xb') as f:
            f.write(candidate)
    if target.resolve(strict=True) != target or target.lstat().st_nlink != 1 or target.read_bytes() != candidate:
        raise ValueError('OUTPUT_DRIFT')
    print(target.name, len(candidate), hashlib.sha256(candidate).hexdigest())


if __name__ == '__main__':
    main()
