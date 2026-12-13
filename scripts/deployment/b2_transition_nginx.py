"""WI012 offline renderer. Inputs and output contain a private ACL. Never log or auto-install."""
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path
import re
import stat
import types

import b2_nginx as site


ROOT = Path(__file__).resolve().parents[2]
PREPARE = "scripts/deployment/backup/b2_evening_pc/prepare.py"
INPUTS = {
    "scripts/deployment/b2_nginx.py": "5fac4ef7993f945fc9c0ad0f53c54dd1a514a8491ddd63e23bed5e139d3518a0",
    "scripts/deployment/frontend_cache.py": "ca3984907efe25c605d49c7324316341f6caa64141a427af4f9746cb6157302d",
    PREPARE: "329189558408484edeaf2affb024a21892843fae4e0120c991e7b17e57d5a7ed",
    "deploy/single-vps/nginx/https.conf.template": "b41dd080c0cf194c8a5dab4406de43f2ab619777e0463d12a7d73e45514e2769",
    "deploy/single-vps/nginx/listening-authenticated-admin-https.conf.template":
        "85985d762d4e497a8f295fa6403304783f667837c704812da2721d62a9293715",
    "deploy/single-vps/nginx/www-alias.conf.template":
        "36e47c9625ba1e20066f3f80101cc30355d5c959b8fe3b1b6a5be03196453264",
    "build/WI-20261212-ATS-020/SHA256SUMS": "91476bd94b8a05fd8c316bb750471700864e3741b8bff4f665e8ba8d499930d6",
    "build/WI-20261212-ATS-046/b2-evening-pc.zip":
        "2253473e9fbfc42e5c489957ab6950a1e3e8a4e3ccdd882779fed68c29f3e734",
    "build/WI-20261212-ATS-047/03/b2-daily.zip":
        "a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a",
}
PREFIX = "/.well-known/atstudio-backup-pilot/"
PLACEHOLDER = "__PINNED_MONITOR_IPV4__"


def check(ok):
    if not ok:
        raise ValueError("B2_TRANSITION_HOLD")


def pinned(name):
    path = ROOT / name
    info = path.lstat()
    check(path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode)
          and info.st_nlink == 1 and info.st_size <= 2 * 1024**2)
    raw = path.read_bytes()
    check(sha256(raw).hexdigest() == INPUTS[name])
    return raw


def preview(first):
    source = {name: pinned(name) for name in INPUTS}
    module = types.ModuleType("reviewed_wi046")
    module.__file__ = str(ROOT / PREPARE)
    exec(compile(source[PREPARE], module.__file__, "exec"), vars(module))
    return module.preview(first)


def fragment(first, policy, draft, legacy):
    # Only the authenticated pilot source may read the extra eight locations.
    addresses = re.findall(r"^        allow ([0-9.]+);$", legacy, re.M)
    check(len(addresses) == 8 and len(set(addresses)) == 1)
    names = ["probe"] + [str(first + timedelta(days=offset)) + ".json" for offset in range(7)]
    routes = [PREFIX + policy + "/" + name for name in names]
    check(draft["policy_id"] == policy and draft["routes"] == routes
          and draft["probe"] == "ATSMON2 " + policy + "\n"
          and draft["nginx_draft"].count(PLACEHOLDER) == 8)
    result = draft["nginx_draft"].replace(PLACEHOLDER, addresses[0])
    # Derive a second expectation from the complete, validated old ACL template.
    expected = ""
    for old, new in zip(["probe"] + [f"2026-12-{d:02d}.json" for d in range(5, 12)], names):
        marker = f"    location = {site.MONITOR}{old} {{\n"
        check(legacy.count(marker) == 1)
        block = marker + legacy.split(marker, 1)[1].split("    }\n", 1)[0] + "    }\n"
        expected += (block.replace("ats-pilot-20261205", policy).replace(old, new)
                     .replace("/http.passwd;", f"/{policy}.passwd;"))
    check(result == expected)
    return result


def render_candidate(active_site, http_config, proxy_config, *, first, worker_policy, monitor_policy):
    """In-memory candidate only. Independently sourced worker and PC policies must agree."""
    check(type(first) is date and date(2026, 12, 13) <= first <= date.max - timedelta(days=6))
    policy = f"ats-b2e-{first:%Y%m%d}"
    check(type(worker_policy) is str and type(monitor_policy) is str
          and worker_policy == monitor_policy == policy)
    check(all(type(data) is bytes for data in (active_site, http_config, proxy_config)))
    draft = preview(first)
    old = site.render_candidate(active_site, http_config, proxy_config).decode("utf8")
    legacy = site._monitor_fragment(active_site.decode("utf8"))
    check(old.count(legacy) == 1 and old.count(PREFIX) == 8 and policy not in old
          and PLACEHOLDER not in old)
    added = fragment(first, policy, draft, legacy)
    candidate = old.replace(legacy, legacy + added, 1)
    check(candidate.count(PREFIX) == 16 and candidate.count(legacy) == 1
          and candidate.count(added) == 1 and not PLACEHOLDER in candidate
          and candidate.replace(added, "", 1) == old)
    return candidate.encode("utf8")
