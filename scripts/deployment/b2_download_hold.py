"""Temporary B2 post-cutover policy. Render in memory on host, never log ACLs.

Apply to the verified WI112 site before replacing the frontend root. Every
subsequent B2 release during the hold must run verify_hold on its final bytes.
Legacy cutover renderers alone still allow downloads. No install or reload here.
"""
from hashlib import sha256


SITE_SHA = "fd99cc60d3b29c648572b2a93bbfa30dfa097339a9b30ffffe4a20f4e6e57eec"
HTTP_SHA = "ce8c9132b1521ea69514f98d02747611acf4118d00ff80531722cdd216f5f80b"
PROXY_SHA = "5a26ccbb7453119c5acc867f1bb905121e015c586d2dc13d34f2fa3bba07eb1a"
BLOCK_SHA = "87552f2aa12ffd4bf57c38cb5dee9b027208ace9b892f3d1a99240ae31d275b7"
ROUTE = b'    location ~ "^/api/tracks/[1-9][0-9]*/download$" {\n'
DENIED = (ROUTE + b"        limit_except GET { deny all; }\n"
          b"        if ($request_method = HEAD) { return 405; }\n"
          b"        return 403;\n    }\n")


def verify_hold(site):
    if site.count(ROUTE) != 1 or site.count(DENIED) != 1:
        raise ValueError("B2_DOWNLOAD_HOLD_MISSING")


def render_candidate(active_site, http_config, proxy_config):
    for data, pin in ((active_site, SITE_SHA), (http_config, HTTP_SHA), (proxy_config, PROXY_SHA)):
        if type(data) is not bytes or sha256(data).hexdigest() != pin:
            raise ValueError("B2_DOWNLOAD_CONFIG_DRIFT")
    if active_site.count(ROUTE) != 1:
        raise ValueError("B2_DOWNLOAD_ROUTE_DRIFT")
    start = active_site.index(ROUTE)
    end = active_site.index(b"\n    }\n", start) + len(b"\n    }\n")
    if sha256(active_site[start:end]).hexdigest() != BLOCK_SHA:
        raise ValueError("B2_DOWNLOAD_BLOCK_DRIFT")
    candidate = active_site[:start] + DENIED + active_site[end:]
    verify_hold(candidate)
    return candidate
