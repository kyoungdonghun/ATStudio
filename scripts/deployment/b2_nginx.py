"""WI-20261212-ATS-005. Render one B2 site in memory. No install or network operations.

The public entry point takes pinned bytes supplied by a separate release process.
The returned buffer contains a private ACL and must stay on the target.
"""
import hashlib
import ipaddress
import re
from pathlib import Path

from frontend_cache import MAPS, SECURITY_HEADERS


TEMPLATES = Path(__file__).resolve().parents[2] / "deploy/single-vps/nginx"
HOST = "atmusic.co.kr"
PILOT = "/opt/atstudio/releases/20261123-b1-library/frontend"
B2 = "/opt/atstudio/releases/20261212-b2-test/frontend"
HTTP_SHA = "ce8c9132b1521ea69514f98d02747611acf4118d00ff80531722cdd216f5f80b"
PROXY_SHA = "5a26ccbb7453119c5acc867f1bb905121e015c586d2dc13d34f2fa3bba07eb1a"
PILOT_SHA = "b53fdb10a39500cd38969e253e0f8e4a603cdde25f09d742925286dac66ec6ea"
MONITOR = "/.well-known/atstudio-backup-pilot/ats-pilot-20261205/"
RECEIPTS = "/var/lib/atstudio-daily-receipts"
PROBE = "    location = " + MONITOR + "probe {"
ANCHOR = "    location = / { return 302 /tracks; }"


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _template(name):
    return (TEMPLATES / (name + ".conf.template")).read_text(encoding="utf8")


def _monitor_fragment(site):
    """Accept only the eight exact blocks written by daily_native/install.configure_https."""
    _require(site.count(PROBE) == site.count(ANCHOR) == 1, "MONITOR_ANCHOR")
    _require(site.count("/.well-known/atstudio-backup-pilot/") == 8, "MONITOR_COUNT")
    fragment = site[site.index(PROBE):site.index(ANCHOR)]
    match = re.search(r"^        allow ([0-9.]+);$", fragment, re.M)
    _require(match, "MONITOR_SOURCE")
    try:
        peer = ipaddress.IPv4Address(match[1])
    except ValueError:
        raise ValueError("MONITOR_SOURCE") from None
    _require(peer.is_global and not peer.is_multicast, "MONITOR_SOURCE")
    expected = ""
    for name in ["probe", *(f"2026-12-{day:02d}.json" for day in range(5, 12))]:
        expected += f"""    location = {MONITOR}{name} {{
        limit_except GET {{ deny all; }}
        satisfy all;
        allow {peer};
        deny all;
        auth_basic "ATStudio backup monitor";
        auth_basic_user_file {RECEIPTS}/http.passwd;
        add_header Cache-Control "private, no-store" always;
        default_type application/octet-stream;
        alias {RECEIPTS}/ats-pilot-20261205/{name};
    }}
"""
    _require(fragment == expected, "MONITOR_CONTRACT")
    return fragment


# Only named SPA paths get the shell. A future SPA or API route needs review.
_UI = (
    "", "tracks(?:/:id)?", "albums(?:/list|/:id)?", "notices(?:/:id)?",
    "subscriptions(?:/checkout(?:/success|/fail)?|/manage)?",
    "marketing/(?:unsubscribe|preferences)", "login", "signup", "email-verify",
    "password-reset", "social-login/:provider", "complete-profile", "profile",
    "playlists(?:/:id(?:/edit)?)?", "likes", "play-history", "licenses(?:/:id)?",
    "downloads", "whitelist-channels", "company-certification/(?:apply|status)",
    "questions(?:/new|/:id)?", "error", "admin",
    "admin/(?:tracks/(?:upload|:id/edit)|albums(?:/new|/:id/edit)?|dashboard|users|subscriptions)",
    "admin/(?:licenses|questions|company-certifications|tags|track-manage|user-subscriptions)",
    "admin/(?:payments|whitelist-channels|notices/(?:new|:id/edit)|mail-campaigns|settings)",
)

# Spring enforces user, role, ownership, policy and subscription constraints.
# No listening-catalog operations, trial auth app, diagnostics or catch-all proxy.
_API = {
    "GET": (
        "utils/(?:public-capabilities|check-email|check-phone|check-nickname)",
        "utils/(?:download-count|subscription-change-preview)", "settings/COMPANY_CERT_GUIDE",
        "users/:id/licenses(?:/:id)?", "licenses/(?:me|:id)", "downloads/history(?:/track-ids)?",
        "tracks/admin(?:/:id(?:/thumbnail|/audio-processing)?)?", "tags/(?:available|admin|:id/deletion-impact)",
        "subscriptions(?:/admin|/:id)?", "user-subscriptions(?:/me/price-changes)?",
        "payments/(?:orders/[A-Za-z0-9_-]+/outcome|subscription-upgrades/outcome)",
        "likes(?:/albums)?", "playlists/capacity",
        "company-certifications/(?:me|:id/documents/:id)", "notices/:id/(?:admin|attachments/:id)",
        "questions/:id/attachments/:id", "admin/stats", "admin/mail-campaigns/:id(?:/recipients)?",
        "admin/whitelist-channels(?:/exports/(?:recent|:id))?",
        "admin/user-subscription-corrections/(?:open|:id)",
        "admin/payments/(?:orders|billing-agreements|subscription-payments|receipts|operation-audit-logs)",
        "admin/payments/(?:settlements|settlement-import-attempts(?:/recovery|/:id)?|refund-preview/:id)",
        "admin/payments/(?:(?:refunds|entitlement-corrections)/:id|reconciliation|reconciliation-incidents)",
    ),
    "POST": (
        "auth/(?:login|social/:provider|refresh|logout|resend-verification|forgot-password|reset-password)",
        "marketing/unsubscribe", "users/me/trial-consent", "tracks/(?:batch|admin/:id/audio-processing/retry)",
        "user-subscriptions/me/(?:reactivate|price-changes/:id/decision)",
        "payments/billing-agreements/(?:prepare|confirm)", "playlists/:id/tracks/batch",
        "whitelist-channels/:id/request", "company-certifications/me/documents",
        "questions/:id/answers", "admin/mail-campaigns/:id/publish", "admin/whitelist-channels/export",
        "admin/subscriptions/:id/price-changes",
        "admin/user-subscription-corrections/(?:preview|:id/(?:approve|execute))",
        "admin/payments/(?:settlements/(?:import|reconcile)|entitlement-correction-preview)",
        "admin/payments/(?:refunds|entitlement-corrections)/:id/(?:approve|execute)",
    ),
    "PUT": (
        "users/me/(?:password|complete-profile)", "whitelist-channels/:id/primary",
        "questions/:id/status", "admin/settings/COMPANY_CERT_GUIDE", "admin/whitelist-channels/:id/status",
        "admin/payments/(?:settlements/:id/ignore|reconciliation-incidents/:id/status)",
    ),
    "DELETE": ("(?:albums|playlists)/:id/tracks/:id",),
    "GET POST": (
        "users", "tracks", "tags", "albums", "playlists", "notices", "questions",
        "company-certifications", "whitelist-channels", "admin/mail-campaigns",
        "admin/user-subscription-corrections", "admin/payments/(?:refunds|entitlement-corrections)",
    ),
    "GET PUT": ("users/(?:me/marketing|:id)", "company-certifications/:id"),
    "GET DELETE": ("questions/:id", "payments/billing-agreements/me"),
    "GET PUT DELETE": ("users/me", "user-subscriptions/me", "(?:tracks|albums|playlists|notices)/:id"),
    "POST PUT": ("(?:albums|playlists)/:id/tracks",),
    "POST DELETE": ("likes/(?:albums/)?:id",),
    "PUT DELETE": ("(?:whitelist-channels|tags)/:id",),
}


def _pattern(paths):
    return ("(?:" + "|".join(paths) + ")").replace(":id", "[1-9][0-9]*").replace(
        ":provider", "(?:google|naver|kakao|GOOGLE|NAVER|KAKAO)"
    )


def _location(regex, methods, body):
    # Quoted expressions permit literal quantifiers in the static-asset regex.
    return (f'    location ~ "^{regex}$" {{\n'
            f'        limit_except {methods} {{ deny all; }}\n'
            + body + "    }\n")


def _locations():
    proxy = "        include /etc/atstudio/nginx/proxy.conf;\n"
    # Copy the complete child limit_conn set, since child directives replace parent limits.
    media = _template("https").split("    # Cover every ID spelling", 1)[1]
    start = media.index(proxy)
    media = media[start:media.index("    }\n", start)]
    _require(media.count("        limit_conn ") == 8 and "limit_rate $ats_media_rate;" in media, "MEDIA_LIMITS")
    result = _location("/" + _pattern(_UI), "GET", SECURITY_HEADERS
                       + "        add_header Cache-Control $ats_html_cache always;\n"
                       + "        try_files /index.html =404;\n")
    result += _location(r"/assets/[A-Za-z0-9_.-]+-[A-Za-z0-9_-]{8,}\.(?:js|css|png|jpg|jpeg|webp|svg|woff2?)",
                        "GET", SECURITY_HEADERS + "        add_header Cache-Control $ats_asset_cache always;\n"
                        + "        try_files $uri =404;\n")
    result += _location(r"/favicon\.ico", "GET", "        try_files $uri =404;\n")
    result += _location(r"/uploads/(?:tracks/thumbnail|(?:albums|playlists)/thumbnails)/[A-Za-z0-9_-]+\.(?:jpg|jpeg|png)",
                        "GET", proxy)
    # Nginx treats GET in limit_except as including HEAD. Prevent a token
    # verification or a download entitlement change via a HEAD probe.
    no_head = "        if ($request_method = HEAD) { return 405; }\n"
    result += _location("/api/auth/verify-email", "GET", no_head + proxy)
    result += _location("/api/tracks/[1-9][0-9]*/download", "GET", no_head + media)
    result += _location("/api/tracks/[1-9][0-9]*/stream", "GET", media)
    for methods, routes in _API.items():
        result += _location("/api/" + _pattern(routes), methods, proxy)
    return result + "    location / { return 404; }\n"


def _candidate(site):
    # Only the validated monitor locations survive from the private site.
    _require(site.count("root " + PILOT + ";") == 1, "PILOT_ROOT")
    _require(site.count(MAPS) == 1, "CACHE_MAPS")
    prefix, marker, _ = _template("listening-authenticated-admin-https").partition(ANCHOR)
    _require(marker and prefix.count("root /opt/atstudio/current/frontend;") == 1, "APEX_TEMPLATE")
    prefix = prefix.replace("__APP_FQDN__", HOST).replace("/opt/atstudio/current/frontend", B2)
    prefix = prefix.replace("/var/lib/atstudio/acme", "/var/lib/atstudio-tls-quarantine/acme")
    prefix = prefix.replace("/etc/atstudio/tls/", "/etc/letsencrypt/live/" + HOST + "/")
    prefix = re.sub(r"^    # (?:Pair only|Exact admin routes).*?\n", "", prefix, flags=re.M)
    result = (MAPS + prefix + "    disable_symlinks on;\n" + _monitor_fragment(site)
              + _locations() + "}\n\n" + _template("www-alias"))
    _require(PILOT not in result and "__APP_FQDN__" not in result, "UNRESOLVED_SITE")
    return result.encode("utf8")


def render_candidate(active_site: bytes, http_config: bytes, proxy_config: bytes) -> bytes:
    """Fail on drift. Never pass configuration bytes or the returned site to logs."""
    for data, digest, reason in (
        (active_site, PILOT_SHA, "PILOT_DRIFT"),
        (http_config, HTTP_SHA, "HTTP_DRIFT"),
        (proxy_config, PROXY_SHA, "PROXY_DRIFT"),
    ):
        _require(hashlib.sha256(data).hexdigest() == digest, reason)
    return _candidate(active_site.decode("utf8"))
