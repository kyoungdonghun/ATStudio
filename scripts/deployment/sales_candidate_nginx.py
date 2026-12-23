"""Offline candidate only. Never install, log or persist the private site bytes.

Start from the reviewed WI014 site, including its monitor ACLs. Do not replay
the old B1 or B2 deployment sequence when constructing a sales candidate.
"""
from hashlib import sha256

import b2_download_hold as hold
import b2_nginx as base
from b2_release_check import public_routes


# Separate from the active upstream and root. No host access in this module.
SOURCE_SHA = "4ed39c4c3f3892a144a7a9b009edf4d2d1a87c31d4156242c3d8440e7d512c61"
CURRENT_ROOT = "root /opt/atstudio/releases/20261213-b2-wi130-ui/frontend;"
CANDIDATE_ROOT = "root /opt/atstudio/releases/sales-candidate/frontend;"
INCLUDE = "        include /etc/atstudio/nginx/proxy.conf;\n"
CANDIDATE_INCLUDE = "        include /etc/atstudio/nginx/proxy-sales-candidate.conf;\n"
UPSTREAM = b"proxy_pass http://127.0.0.1:18081;"
SALES_UPSTREAM = b"proxy_pass http://127.0.0.1:18082;"


def _once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("SALES_ROUTE_DRIFT")
    return text.replace(old, new)


def _routes(downloads_enabled):
    # Reconstruct the exact audited block, including the independent B2 hold.
    routes = base._locations()
    start = routes.index(hold.ROUTE.decode())
    end = routes.index('    location ~ "^/api/tracks/[1-9][0-9]*/stream$"')
    original = routes[start:end]
    held = _once(routes, original, hold.DENIED.decode())
    source = _once(held, public_routes.FALLBACK, public_routes.additions() + public_routes.FALLBACK)

    # Only explicit read routes survive. Even GET payment endpoints can run
    # provider lookups. Email verification consumes a token, so omit it too.
    allowed = routes if downloads_enabled else held
    allowed = _once(allowed, base._location("/api/auth/verify-email", "GET",
                    "        if ($request_method = HEAD) { return 405; }\n" + INCLUDE), "")
    for methods, paths in base._API.items():
        old = base._location("/api/" + base._pattern(paths), methods, INCLUDE)
        reads = [path for path in paths if not path.startswith(("payments/", "admin/payments/"))]
        replacement = ""
        if "GET" in methods.split() and reads:
            replacement = base._location("/api/" + base._pattern(reads), "GET", INCLUDE)
        allowed = _once(allowed, old, replacement)
    post = base._location("/api/(?:auth/(?:login|logout|refresh)|tracks/batch)", "POST", INCLUDE)
    allowed = _once(allowed, public_routes.FALLBACK, post + public_routes.FALLBACK)
    return source, allowed.replace(INCLUDE, CANDIDATE_INCLUDE)


def render_candidate(active_site, http_config, proxy_config, *, downloads_enabled=False):
    """Return site and dedicated proxy snippet. A different source requires review."""
    if type(downloads_enabled) is not bool:
        raise ValueError("SALES_DOWNLOAD_POLICY")
    for data, pin in ((active_site, SOURCE_SHA), (http_config, base.HTTP_SHA),
                      (proxy_config, base.PROXY_SHA)):
        if type(data) is not bytes or sha256(data).hexdigest() != pin:
            raise ValueError("SALES_SOURCE_DRIFT")
    source, candidate = _routes(downloads_enabled)
    site = _once(active_site.decode(), CURRENT_ROOT, CANDIDATE_ROOT)
    site = _once(site, source, candidate)
    if INCLUDE in site or "/trial/" in site or "trial-consent" in site:
        raise ValueError("SALES_LEGACY_ROUTE")
    if not downloads_enabled:
        hold.verify_hold(site.encode())
    return site.encode(), _once(proxy_config, UPSTREAM, SALES_UPSTREAM)


def verify_candidate(site, proxy, active_site, http_config, proxy_config, *, downloads_enabled=False):
    """Require exact final bytes, including earlier locations and all monitor rules."""
    expected = render_candidate(active_site, http_config, proxy_config, downloads_enabled=downloads_enabled)
    if type(site) is not bytes or type(proxy) is not bytes or (site, proxy) != expected:
        raise ValueError("SALES_OUTPUT_DRIFT")
