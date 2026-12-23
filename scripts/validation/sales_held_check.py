"""Offline matrix check. No running app, network request, or release change."""
import argparse
from collections import Counter
import csv
import os
from pathlib import Path
import re
import sys
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/deployment"))
import sales_integrated as integrated
from sales_pc import edge

EXCLUDED = {"POST /api/users/me/trial-consent", "DELETE /api/users/me"}
ROLE_COUNTS = Counter(A=24, M=4, P=5, U=2, B=2)
ROUTE_SUITE = "SalesHeldRoutesTest"
SUPPORT_SUITES = {"AuthControllerTest", "EmailServiceTest", "SalesJourneyTest",
                  "SubscriptionUpgradeCommandIntegrationTest", "TrackServiceAudioProcessingTest"}


def check(condition, message):
    if not condition:
        raise SystemExit("FAIL " + message)


def concrete(template):
    return re.sub(r"\{[A-Za-z]+\}", "1",
                  template.replace("{provider}", "google").replace("{key}", "site_title"))


def inventory(rows):
    os.environ["ATS_STOREFRONT_PRICING"] = "18"
    import sales_storefront_relay as relay

    api = set(integrated.base.inventory())
    pricing = set(relay.MANIFEST.read_text("ascii").splitlines())
    journey = set(relay.MANIFEST.with_name("journey-routes.txt").read_text("ascii").splitlines())
    initial = set(integrated.ROUTES.read_text("ascii").splitlines())
    check(initial < journey < pricing < api and
          tuple(map(len, (initial, journey, pricing, api))) == (125, 129, 132, 171), "release sets")
    held = {row["operation"] for row in rows}
    check(len(rows) == len(held) == 37 and held.isdisjoint(EXCLUDED)
          and api - pricing == held | EXCLUDED, "exact held set")
    check(Counter(row["role"] for row in rows) == ROLE_COUNTS, "role count")
    check(len({row["control"] for row in rows}) == 28 and
          all(row["control"].startswith("GET ") for row in rows), "read controls")
    pc = ({"POST " + p for p in edge.POST} | {"GET " + p.split("?")[0] for p in edge.GET}
          | {"GET /api/auth/verify-email", "GET /api/payments/orders/{orderID}/outcome"})
    check(len(pc) == 12 and pc < pricing, "PC edge")
    allows = relay.routes().fullmatch
    for route in api:
        check(bool(allows(concrete(route))) == (route in pricing), "relay " + route)

    router = (ROOT / "frontend/src/router/index.tsx").read_text("utf8")
    selling = router.split("const sellingRoutes", 1)[1].split("function pilotUser", 1)[0]
    paths = [p if p.startswith("/") else "/admin/" + p
             for p in re.findall(r"path: '([^']+)'", selling) if p != "*"]
    check(len(paths) == len(set(paths)) == 58 and set(paths) == set(integrated.PAGES), "selling router")
    check(sum(p.startswith("/admin") for p in paths) == 21, "admin routes")
    for row in rows:
        check(row["control"] in pricing, "control " + row["operation"])
        if row["operation"] == "DELETE /api/payments/billing-agreements/me":
            check(row["screen"] == "-", "standalone billing cancellation has no page")
        else:
            check(row["screen"] in paths, "screen " + row["operation"])
            check(row["screen"].startswith("/admin") == (row["role"] == "A"), row["operation"])
    print("PASS 171 relay checks / 132 pricing / 37 holds / 2 separate exclusions / 12 PC routes")
    print("PASS 58 router declarations / 21 admin / 36 screen references / 1 standalone action absent")


def junit(rows, folder):
    # Gradle can emit multiple cases with the same display name. An ambiguous
    # reference cannot stand in for one distinct business execution.
    passed = []
    names = Counter()
    suites = set()
    for path in folder.glob("TEST-*.xml"):
        report = ElementTree.parse(path).getroot()
        cases = report.findall("testcase")
        check(report.tag == "testsuite" and report.get("tests") == str(len(cases))
              and all(report.get(field) == "0" for field in ("failures", "errors", "skipped")),
              "incomplete or unsuccessful JUnit suite " + path.name)
        for case in cases:
            check(not any(case.find(tag) is not None for tag in ("failure", "error", "skipped")),
                  "JUnit case did not pass " + path.name)
            classname = case.attrib["classname"]
            check(classname.startswith("com.atstudio.atstudio.") and path.stem == "TEST-" + classname,
                  "JUnit class mismatch " + path.name)
            suite = classname.rsplit(".", 1)[-1].split("$")[0]
            suites.add(suite)
            if suite == ROUTE_SUITE:
                names[case.attrib["name"]] += 1
            else:
                passed.append((suite, case.attrib["name"]))
    check(names == Counter(row["operation"] for row in rows), "JUnit held route names")
    expected = {row["behaviorSuite"] for row in rows} | SUPPORT_SUITES | {ROUTE_SUITE}
    check(suites == expected, "combined JUnit class set " + str(sorted(expected ^ suites)))
    matches = set()
    for row in rows:
        evidence = [(suite, title) for suite, title in passed
                    if suite == row["behaviorSuite"] and row["caseTitleContains"] in title]
        check(len(evidence) == 1 and evidence[0] not in matches, "business case " + row["operation"])
        matches.add(evidence[0])
    print(f"PASS 37 JUnit route names / 37 distinct business cases, {len(passed) + len(names)} passed, 0 skipped")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--junit", type=Path, help="Gradle XML from all 26 classes with encoder enabled and no skips")
    args = parser.parse_args()
    with Path(__file__).with_name("sales_held_operations.psv").open(encoding="utf8") as source:
        matrix = list(csv.DictReader(source, delimiter="|"))
    check(all(None not in row and all(value and value.strip() == value for value in row.values())
              for row in matrix), "missing, blank or extra matrix field")
    inventory(matrix)
    if args.junit:
        junit(matrix, args.junit)
