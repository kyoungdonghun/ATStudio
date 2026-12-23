"""Local TEST/HOLD artifacts only. No service, active config or credentials are read."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tempfile
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = Path(__file__).with_name("sales_release_hold.conf.in")
CLASSES = "BOOT-INF/classes/"
PACKAGE = CLASSES + "com/atstudio/atstudio/"
REQUIRED = {
    "config/SalesRelease", "controller/PurchaseConsentController", "controller/SalesRefundController",
    "config/RestrictedSales", "service/SalesRecordingController",
    "service/SalesOrderEvidence", "service/SalesRefundPolicy", "service/SalesPeriodGrant",
    "service/SalesLicenseEvidence",
}
DDL = ("schema.sql", "sales-order-evidence.sql", "sales-license-evidence.sql", "sales-refund.sql")
# The historical B2 controller scanner deliberately omits these non-sales surfaces.
SKIP = {"SpaForwardController", "ListeningCatalogController", "ListeningThumbnailController",
        "AdminStorageIntegrityController", "AdminTrackAudioAnalysisController"}
SALES_POSTS = {"POST /api/payments/billing-agreements/consent",
               "POST /api/admin/payments/refund-preview/{paymentId}/annual"}
CAPABILITY = "GET /api/utils/public-capabilities"
RECORDING = "POST /api/admin/tracks/{trackId}/recording"
MAIN_ROUTES_SHA = "39d40af187db2f4129b81f9133ee73fc67d5883cbc0ff4c97102e9bd38773b07"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def fingerprint(raw):
    return sha256(raw).hexdigest()


def inventory():
    """Design review inventory only. No new nginx permission follows a controller change."""
    def scan(tree):
        rows = []
        package = ROOT / "src" / tree / "java/com/atstudio/atstudio"
        for path in package.rglob("*Controller.java"):
            if path.stem in SKIP:
                continue
            source = path.read_text(encoding="utf-8")
            prefix = re.search(r'@RequestMapping\("([^"]+)"\)', source)
            for method, suffix in re.findall(
                    r'@(Get|Post|Patch|Put|Delete)Mapping(?:\((?:\s*value\s*=\s*)?"([^"]+)")?', source):
                rows.append(method.upper() + " " + (prefix[1] if prefix else "") + suffix)
        return sorted(rows)
    base, extra = scan("main"), scan("salesCandidate")
    require(fingerprint("\n".join(base).encode()) == MAIN_ROUTES_SHA, "MAIN_ROUTES_CHANGED")
    require(extra == sorted(SALES_POSTS), "SALES_ROUTES_CHANGED")
    local = scan("salesRelease")
    require(local == [RECORDING], "LOCAL_ROUTES_CHANGED")
    return {route: ("proxy" if route == CAPABILITY else "deny") for route in base + extra + local}


def release_id(value):
    require(re.fullmatch("[a-z0-9][a-z0-9-]{7,63}", value), "RELEASE_ID")
    return value


def checked_id(raw, expected):
    data = release_id(expected).encode()
    require(raw == data, "MIXED_RELEASE")


def verify_jar(path, expected):
    with ZipFile(path) as jar:
        entries = jar.namelist()
        require(len(entries) == len(set(entries)), "DUPLICATE_ENTRY")
        metadata = jar.read("META-INF/MANIFEST.MF").replace(b"\r\n ", b"").splitlines()
        start = [line for line in metadata if line.startswith(b"Start-Class:")]
        require(start == [b"Start-Class: com.atstudio.atstudio.config.SalesRelease"], "ENTRY_POINT")
        require(CLASSES + "atstudio-sales-release" in entries and
                all(PACKAGE + c + ".class" in entries for c in REQUIRED), "MISSING_SALES_CODE")
        require(jar.read(CLASSES + "atstudio-sales-release").strip() == b"TEST HOLD", "RELEASE_MODE")
        require(not ({CLASSES + "atstudio-b2-test", CLASSES + "atstudio-sales-candidate",
                      PACKAGE + "config/SalesCandidate.class"} & set(entries))
                and not any("/FixedTrack221" in name for name in entries), "WRONG_VARIANT")
        checked_id(jar.read(CLASSES + "atstudio-sales-release-id"), expected)
        hashes = {}
        for name in DDL:
            source = ROOT / ("src/main/resources" if name == "schema.sql" else "src/salesCandidate/resources")
            data = jar.read(CLASSES + name)
            require(data == (source / name).read_bytes(), "SCHEMA_DRIFT")
            hashes[name] = fingerprint(data)
        return hashes


def ordinary(path):
    require(not path.is_symlink() and not path.is_junction() and path.resolve() == path.absolute(),
            "INDIRECT_PATH")


def read_web(web, expected):
    ordinary(web)
    files = {}
    for item in web.rglob("*"):
        ordinary(item)
        key = item.relative_to(web).as_posix()
        if key == "assets" and item.is_dir():
            continue
        require(item.is_file() and (key in ("index.html", "release-id.txt")
                or re.fullmatch(r"assets/[a-zA-Z0-9_-]+\.(js|css)", key)), "WEB_MEMBER")
        files[key] = item.read_bytes()
    checked_id(files["release-id.txt"], expected)
    html = files["index.html"].decode("utf-8")
    assets = set(files) - {"index.html", "release-id.txt"}
    require(len(assets) == 2 and {Path(a).suffix for a in assets} == {".css", ".js"}
            and {"/" + key for key in assets} == set(re.findall(r'(?:src|href)="([^"]+)"', html)) - {"data:,"},
            "WEB_LINKS")
    require(any(b'"' + expected.encode() + b'"' in files[k] for k in assets if k.endswith(".js")), "WEB_ID")
    return files


def render(files):
    rows = []
    for name in sorted(files):
        if name.startswith("assets/"):
            require(re.fullmatch(r"assets/[a-zA-Z0-9_-]+\.(js|css)", name), "ASSET_PATH")
            rows.append("        location = /%s { try_files $uri =404; }" % name)
    template = TEMPLATE.read_bytes()
    require(template.count(b"__ASSETS__") == 1 and template.count(b"__ID__") == 1, "TEMPLATE")
    identity = release_id(files["release-id.txt"].decode("ascii"))
    return template.replace(b"__ID__", identity.encode()).replace(b"__ASSETS__", "\n".join(rows).encode())


def describe(bundle, expected):
    ordinary(bundle)
    for key in ("app.jar", "nginx.conf", "manifest.json", "logs"):
        ordinary(bundle / key)
    require({f.name for f in bundle.iterdir()} - {"manifest.json"} ==
            {"app.jar", "nginx.conf", "web", "logs"} and (bundle / "logs").is_dir(), "LAYOUT")
    jar = bundle / "app.jar"
    files = read_web(bundle / "web", expected)
    config = render(files)
    require(config == (bundle / "nginx.conf").read_bytes(), "PROXY_DRIFT")
    manifest = {
        "releaseId": expected, "environment": "TEST", "phase": "HOLD", "contractVersion": 1,
        "signupEnabled": False, "checkoutEnabled": False, "downloadsEnabled": False,
        "app": fingerprint(jar.read_bytes()), "sql": verify_jar(jar, expected),
        "web": {k: fingerprint(v) for k, v in files.items()},
        "proxy": fingerprint(config), "template": fingerprint(TEMPLATE.read_bytes()),
        "inventory": inventory(),
    }
    return (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()


def verify(bundle, expected):
    raw = describe(bundle, expected)
    require(raw == (bundle / "manifest.json").read_bytes(), "BUNDLE_DRIFT")
    return fingerprint(raw)


def assemble(output, expected, jar, web):
    release_id(expected)
    ordinary(output)
    ordinary(jar)
    output.mkdir(parents=True, exist_ok=True)
    destination = output / expected
    with tempfile.TemporaryDirectory(dir=output) as temp:
        stage = Path(temp) / "bundle"
        stage.mkdir()
        (stage / "logs").mkdir()
        (stage / "app.jar").write_bytes(jar.read_bytes())
        files = read_web(web, expected)
        for name, data in files.items():
            target = stage / "web" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        (stage / "nginx.conf").write_bytes(render(files))
        (stage / "manifest.json").write_bytes(describe(stage, expected))
        digest = verify(stage, expected)
        if destination.exists():
            require(verify(destination, expected) == digest, "RELEASE_ID_IN_USE")
        else:
            stage.rename(destination)
    return digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["assemble", "verify"])
    args = parser.parse_args()
    try:
        expected = release_id(os.environ.get("ATS_SALES_RELEASE_ID", ""))
        output = ROOT / "build/sales-bundles"
        if args.action == "assemble":
            jar, = (ROOT / "build/libs").glob("*-sales-release.jar")
            digest = assemble(output, expected, jar, ROOT / "frontend/dist-sales-release")
        else:
            digest = verify(output / expected, expected)
        print("TEST HOLD", expected, digest)
    except (BadZipFile, OSError, KeyError, ValueError, RuntimeError):
        parser.error("Missing, inconsistent or non-HOLD release inputs. No release accepted.")


if __name__ == "__main__":
    main()
