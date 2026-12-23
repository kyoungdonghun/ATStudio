"""Generate opt-in, loopback-only nginx config against an already verified HOLD bundle."""
from pathlib import Path
import os
import json
import re
import sales_release as hold

TEMPLATE = Path(__file__).with_name("sales_release_restricted.conf.in")
RECORDING = hold.RECORDING
ALLOWED = hold.SALES_POSTS | {hold.CAPABILITY, RECORDING, "GET /api/users/me", "GET /api/subscriptions",
    "GET /api/tracks", "GET /api/tracks/{trackId}/stream", "POST /api/auth/login",
    "POST /api/auth/logout", "POST /api/payments/billing-agreements/prepare"}


def render(files):
    hold.require(ALLOWED <= set(hold.inventory()), "UNKNOWN_ROUTE")
    rows = []
    for name in sorted(files):
        if name.startswith("assets/"):
            hold.require(re.fullmatch(r"assets/[a-zA-Z0-9_-]+\.(js|css)", name), "ASSET_PATH")
            rows.append('        location = /%s { if ($request_method !~ "^(GET|HEAD)$") { return 405; } try_files $uri =404; }' % name)
    for route in sorted(ALLOWED):
        method, path = route.split()
        match = "= " + path
        if "{" in path:
            match = "~ ^" + re.sub(r"\{(paymentId|trackId)\}", "[1-9][0-9]*", path) + "$"
        rows.append("        location " + match + " {")
        rows.append("            if ($request_method != %s) { return 405; }" % method)
        if method == "POST":
            rows.extend(['            if ($http_origin != "http://$http_host") { return 403; }',
                         '            if ($content_type != "application/json") { return 415; }'])
        else:
            rows.extend(['            proxy_pass_request_body off;',
                         '            proxy_set_header Content-Length "";',
                         '            proxy_set_header Authorization $http_authorization;',
                         '            proxy_set_header Range $http_range;',
                         '            proxy_set_header X-ATStudio-Client-IP $remote_addr;'])
        rows.append("            proxy_pass http://127.0.0.1:18083;")
        rows.append("        }")
    template = TEMPLATE.read_text(encoding="utf-8")
    hold.require(template.count("__LOCATIONS__") == 1 and template.count("__ID__") == 1, "TEMPLATE")
    identity = hold.release_id(files["release-id.txt"].decode("ascii"))
    return template.replace("__ID__", identity).replace("__LOCATIONS__", "\n".join(rows)).encode()


def stage(output, identity):
    bundle = output / hold.release_id(identity)
    digest = hold.verify(bundle, identity)
    files = hold.read_web(bundle / "web", identity)
    config = render(files)
    proof = json.dumps({"phase":"RESTRICTED","environment":"TEST","releaseId":identity,
                        "holdManifest":digest,"config":hold.fingerprint(config),
                        "routes":sorted(ALLOWED)}, indent=2, sort_keys=True).encode()
    # Keep default HOLD bundle immutable. Use nginx -p <bundle>/ -c <absolute alternate config>.
    destination = output / "restricted-local" / identity
    for folder in [destination.parent, destination]:
        hold.ordinary(folder)
        folder.mkdir(exist_ok=True)
    for name, data in [("nginx.conf",config),("manifest.json",proof)]:
        path = destination / name
        hold.ordinary(path)
        if not path.exists():
            with path.open("xb") as stream:
                stream.write(data)
        hold.require(path.read_bytes() == data, "RESTRICTED_DRIFT")
    return hold.fingerprint(proof)


if __name__ == "__main__":
    print("TEST RESTRICTED", stage(hold.ROOT / "build/sales-bundles", os.environ["ATS_SALES_RELEASE_ID"]))
