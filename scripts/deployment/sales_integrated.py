"""Assemble an immutable loopback-only integrated TEST rehearsal. No deployment."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import sales_release as base
from sales_release import fingerprint, ordinary, require

ID = "ats-local-13r-20261220"
OUTPUT = base.ROOT / "build/sales-integrated"
ROUTES = base.ROOT / "src/salesRelease/resources/integrated-routes.txt"
TEMPLATE = Path(__file__).with_name("sales_integrated.conf.in")
PIN = "436ad14d6de992c515bd74c0bc9c0712f1951719ef05e6eaedbf1b7f8a8585eb"
ART = r"/uploads/(tracks/thumbnail|albums/thumbnails|playlists/thumbnails)/[A-Za-z0-9_-]{1,128}[.](png|jpg|jpeg|webp)"
STATIC = r"assets/[A-Za-z0-9_-]+(?:[.]module-[A-Za-z0-9_-]+)?[.](?:js|css)"
# Pinned against the full selling router. The React '*' is an in-app 404, never a proxy fallback.
PAGES = """
/ /tracks /tracks/:trackId /albums /albums/list /albums/:albumId /subscriptions /notices
/notices/:noticeId /marketing/unsubscribe /marketing/preferences /login /signup /email-verify
/password-reset /social-login/:provider /complete-profile /playlists /playlists/:playlistId
/playlists/:playlistId/edit /profile /likes /play-history /licenses /licenses/:licenseId /downloads
/subscriptions/checkout /subscriptions/checkout/success /subscriptions/checkout/fail
/subscriptions/manage /whitelist-channels /company-certification/apply /company-certification/status
/questions /questions/new /questions/:questionId /error /admin /admin/tracks/upload
/admin/tracks/:trackId/edit /admin/albums /admin/albums/new /admin/albums/:albumId/edit
/admin/dashboard /admin/users /admin/subscriptions /admin/licenses /admin/questions
/admin/company-certifications /admin/tags /admin/track-manage /admin/user-subscriptions
/admin/payments /admin/whitelist-channels /admin/notices/new /admin/mail-campaigns
/admin/notices/:noticeId/edit /admin/settings
""".split()
EXTRA_HOLDS = {
    "GET /api/admin/storage-integrity": "maintenance",
    "GET /api/admin/tracks/audio-analysis/dry-run": "maintenance",
    "GET /api/tracks/admin/listening-catalog": "pilot-only",
    "PUT /api/tracks/admin/listening-catalog": "pilot-only",
    "POST /api/tracks/admin/listening-catalog/reconcile": "pilot-only",
}


def policy(raw):
    raw = raw.replace(b"\r\n", b"\n")
    require(fingerprint(raw) == PIN, "ROUTE_PIN")
    allow = set(raw.decode("ascii").splitlines())
    inventory = set(base.inventory())
    require(allow <= inventory and len(allow) == 125, "INVENTORY")
    matrix = {}
    for route in sorted(inventory):
        if route in allow:
            reason = "proxy"
        elif route.endswith("/download"):
            reason = "hold:original"
        elif any(k in route for k in ("payments/", "subscriptions/", "subscription-corrections")):
            reason = "hold:financial-or-entitlement-change"
        elif "/tracks" in route:
            reason = "hold:ingestion-retry-or-removal"
        elif any(k in route for k in ("mail-campaigns", "marketing", "/auth/")):
            reason = "hold:identity-or-messaging"
        elif "whitelist-channels" in route:
            reason = "hold:registration-or-export"
        elif "company-certifications" in route:
            reason = "hold:certification"
        else:
            require("/users" in route or "/admin/settings/" in route, "UNCLASSIFIED")
            reason = "hold:account-or-settings-mutation"
        matrix[route] = reason
    return matrix


def pattern(path):
    return re.sub(r"\{[A-Za-z]+\}|:[A-Za-z]+", lambda p: (
        "[A-Za-z0-9_-]{1,128}" if p[0] in ("{key}", "{orderID}", ":provider")
        else "[1-9][0-9]{0,18}"), path)


def render(files):
    rows = []
    for key in sorted(files):
        if key.startswith("assets/"):
            require(re.fullmatch(STATIC, key), "ASSET")
            rows.append('        location = /%s { if ($request_method !~ "^(GET|HEAD)$") { return 405; } try_files $uri =404; }' % key)
    for page in PAGES + ["/sales-lab", "/index.html"]:
        location = '~ "^' + pattern(page) + '$"' if ":" in page else "= " + page
        rows.append('        location %s { if ($request_method !~ "^(GET|HEAD)$") { return 405; } try_files /index.html =503; }' % location)
    groups = defaultdict(list)
    for route, mode in policy(ROUTES.read_bytes()).items():
        if mode == "proxy":
            method, path = route.split()
            groups[pattern(path)].append(method)
    groups[ART] = ["GET"]
    # Match Spring's multipart request ceiling on the three forms that accept
    # up to five 20 MiB attachments. No content is accepted on GET or DELETE.
    attachment_forms = {pattern(p) for p in ("/api/notices", "/api/notices/{noticeId}", "/api/questions")}
    for path, methods in sorted(groups.items()):
        rows.extend([
            '        location ~ "^' + path + '$" {',
            '            if ($request_method !~ "^(' + "|".join(methods) + ')$") { return 405; }',
            '            proxy_pass http://127.0.0.1:18083;',
            *(['            client_max_body_size 120m;'] if path in attachment_forms else []),
            '        }'])
    template = TEMPLATE.read_text(encoding="ascii")
    require(fingerprint(template.encode()) == "e6aa430934d7a5aa4b650a0214e490d6ea28e3372b6e80a1a2d20fcade1883d2", "PROXY_TEMPLATE")
    return template.replace("__ID__", ID).replace("__LOCATIONS__", "\n".join(rows)).encode()


def read_web(web):
    ordinary(web)
    files = {}
    for item in web.rglob("*"):
        ordinary(item)
        name = item.relative_to(web).as_posix()
        if name == "assets" and item.is_dir():
            continue
        require(item.is_file() and (name in ("index.html", "release-id.txt") or
                                   re.fullmatch(STATIC, name)), "WEB_FILE")
        files[name] = item.read_bytes()
    base.checked_id(files["release-id.txt"], ID)
    html = files["index.html"].decode()
    links = set(re.findall(r'(?:src|href)="([^"]+)"', html)) - {"data:,"}
    require(all(link.startswith("/assets/") and link[1:] in files for link in links), "WEB_LINKS")
    entry, = [link[1:] for link in links if link.endswith(".js")]
    require(ID.encode() in files[entry] and b"INTEGRATED" in files[entry] and
            b"/sales-lab" in files[entry], "ENTRY")
    seen = set()
    pending = [link[1:] for link in links]
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        require(name in files, "MISSING_CHUNK")
        seen.add(name)
        if name.endswith(".js"):
            for dep in re.findall(rb"""["'](?:[.]/|/?assets/)([A-Za-z0-9_.-]+[.](?:js|css))["']""", files[name]):
                pending.append("assets/" + dep.decode())
    require(seen == set(files) - {"index.html", "release-id.txt"} and
            any(n.endswith(".css") for n in seen), "ASSET_GRAPH")
    contract = json.dumps(ROUTES.read_text(encoding="ascii").splitlines(), separators=(",", ":")).encode()
    require(sum(files[name].count(contract) for name in seen if name.endswith(".js")) == 1,
            "WEB_ROUTE_DRIFT")
    require(any(b"x-atstudio-app-mode" in files[name].lower() for name in seen if name.endswith(".js")),
            "WEB_MODE")
    return files


def describe(folder):
    ordinary(folder)
    for name in ("app.jar", "nginx.conf", "manifest.json", "logs"):
        ordinary(folder / name)
    require({x.name for x in folder.iterdir()} - {"manifest.json"} ==
            {"web", "app.jar", "nginx.conf", "logs"} and (folder / "logs").is_dir(), "LAYOUT")
    require(not any((folder / "logs").iterdir()), "DIRTY_RUNTIME")
    jar = folder / "app.jar"
    sql = base.verify_jar(jar, ID)
    with ZipFile(jar) as z:
        matrix = policy(z.read(base.CLASSES + "integrated-routes.txt"))
        require(all(base.PACKAGE + "config/" + name + ".class" in z.namelist()
                    for name in ("IntegratedRoutes", "IntegratedAttachmentPolicy")), "MISSING_FILTER")
    files = read_web(folder / "web")
    config = render(files)
    require(config == (folder / "nginx.conf").read_bytes(), "PROXY_DRIFT")
    manifest = {
        "releaseId": ID, "phase": "INTEGRATED", "environment": "TEST", "contractVersion": 1,
        "signupEnabled": False, "downloadsEnabled": False, "checkoutEnabled": False,
        "app": fingerprint(jar.read_bytes()), "sql": sql, "proxy": fingerprint(config),
        "web": {key: fingerprint(data) for key, data in files.items()},
        "inventory": matrix, "excluded": EXTRA_HOLDS, "pages": PAGES + ["/sales-lab"],
    }
    return (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()


def verify(folder):
    manifest = describe(folder)
    require((folder / "manifest.json").read_bytes() == manifest and
            folder.name == fingerprint(manifest), "BUNDLE_DRIFT")
    return folder.name


def assemble(output, jar, web):
    ordinary(output)
    ordinary(jar)
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as tmp:
        stage = Path(tmp) / "bundle"
        (stage / "logs").mkdir(parents=True)
        (stage / "app.jar").write_bytes(jar.read_bytes())
        files = read_web(web)
        for name, data in files.items():
            target = stage / "web" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        (stage / "nginx.conf").write_bytes(render(files))
        manifest = describe(stage)
        (stage / "manifest.json").write_bytes(manifest)
        dest = output / fingerprint(manifest)
        ordinary(dest)
        if not dest.exists():
            stage.rename(dest)
        return verify(dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["assemble", "verify"])
    parser.add_argument("digest", nargs="?")
    args = parser.parse_args()
    if args.action == "assemble":
        jar, = (base.ROOT / "build/sales-integrated-java/libs").glob("*-sales-release.jar")
        digest = assemble(OUTPUT, jar, base.ROOT / "frontend/dist-sales-integrated")
    else:
        require(re.fullmatch("[a-f0-9]{64}", args.digest or ""), "DIGEST")
        digest = verify(OUTPUT / args.digest)
    print("TEST INTEGRATED", ID, digest)
