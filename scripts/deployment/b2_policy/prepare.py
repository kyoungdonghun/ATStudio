"""WI043. Make a private, inert review bundle from the approved WI007 source snapshot.

No deployment, delivery or approval token. A change to source requires re-review
of the line references, the business fields and the publication controls.
"""
from __future__ import annotations

import argparse
import html
import io
import json
import re
import sys
import tempfile
import zipfile
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bind
from bind import Hold, fingerprint, require

ROOT = Path(__file__).resolve().parents[3]
AREA = ROOT / "build/WI-20261213-ATS-043"
INPUT = ROOT / "build/WI-20261212-ATS-007/review/ATStudio_B2_policy_review_20261212.zip"
SHA = "1dd918fb193a6d795c156a1cfb1200ebcac66fc5e66f6d99045eae0177455722"
FILES = {"terms": "01-terms.txt", "notice": "02-notice.txt",
         "privacy": "03-privacy.txt", "marketing": "04-marketing.txt"}
WEB = {"terms": "terms.html", "notice": "privacy.html"}
TITLES = {"terms": "가오픈 이용약관", "notice": "개인정보처리방침"}
STOP_BEFORE_RELEASE = [
    "ACTUAL_OPENING_DATE_AND_INDEPENDENT_CONTENT_APPROVAL",
    "PROCESSOR_AND_MAILBOX_CONTRACTS_SUBPROCESSING_AND_TRANSFERS",
    "LEDGER_AND_BACKUP_RETIREMENT_LOG_AND_MAILBOX_ERASURE",
    "APPLICATION_AND_PROXY_AND_DISPATCH_VERIFICATION",
]
CLOSE = ("가오픈 종료일은 모든 이용자에게 미리 사이트 공지로 안내합니다. "
         "수신 가능한 이메일로 가입한 회원에게는 메일로도 알리며, 메일을 받을 수 없는 시험 계정에는 사이트 공지로 안내합니다.")
ADS = "가오픈 중에는 수신 동의를 선택해도 광고 이메일을 보내지 않습니다."
NO_PHONE = "가입하거나 프로필을 수정할 때 회사 전화번호는 수집하지 않습니다."
ALERTS = "계정 인증·보안, 결제 시험 결과, 약관 변경과 서비스 관리에 필요한 안내는 광고 수신 여부와 관계없이 발송할 수 있습니다."
PASSES = "기존 지인 선공개 회원은 새 이용조건을 확인한 뒤 남은 횟수와 원래 만료일을 그대로 적용받습니다."
NOT_REGISTERED = "통신판매업 신고번호 없음"
ERASURE = ("회원 탈퇴와 가오픈 종료 중 먼저 오는 때에 시험 계정 이용을 차단하고 시험 개인정보를 파기합니다. "
           "별도 보존 근거가 있는 기록만 필요한 범위와 기간에 한해 분리 보관합니다. "
           "동의 기록이나 시험 결제 기록에 정식 판매 거래의 보유기간을 일괄 적용하지 않습니다.")
BACKUPS = ("백업 사본은 일반 서비스와 분리해 접근을 제한합니다. 탈퇴 또는 종료 시 파기 대장에 복원 제외 사실을 기록합니다. "
           "백업을 복원할 때는 최신 대장과 대조해 이미 파기한 계정의 정보를 제거하며, 대조를 마치기 전에는 회원 서비스에 사용하지 않습니다. "
           "복원 차단과 백업 사본 자체의 폐기는 별도 절차입니다.")
DAY_RE = re.compile(r"\d{4}-\d{2}-\d{2}", re.ASCII)


def date_checked(day: str) -> str:
    try:
        require(type(day) is str and DAY_RE.fullmatch(day) and date.fromisoformat(day).isoformat() == day, "OPENING_DATE")
    except ValueError:
        raise Hold("OPENING_DATE") from None
    return day


def private_sources(raw: bytes) -> dict[str, list[str]]:
    require(len(raw) == 28459 and fingerprint(raw) == SHA, "UNREVIEWED_ARCHIVE")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries = sorted(archive.namelist())
        require(len(entries) == 6 and archive.testzip() is None, "INPUT_SET")
        sources = {}
        for idx, key in enumerate(FILES, 1):
            name = entries[idx - 1]
            require(name.startswith(f"{idx:02d}-") and name.endswith(".txt"), "INPUT_ROLE")
            lines = archive.read(name).decode("utf-8").splitlines()
            require(len(lines) == [352, 305, 27, 18][idx - 1], "INPUT_LINES")
            sources[key] = ["", *lines]  # WI007 review copies use one-based line ordinals.
    return sources


def identity(source):
    lines = source["notice"]
    # Use only the approved operator identity in notice article 1 and the approved contact.
    office = [line.split(":", 1)[1].strip() for line in lines[12:16]]
    require(len(office) == 4 and all(office), "OPERATOR")
    contacts = {mail for doc in source.values() for line in doc
                for mail in re.findall(r"[A-Za-z0-9._+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", line)}
    require(len(contacts) == 1, "CONTACT")
    contact, = contacts
    require(all(contact in "\n".join(doc) for doc in source.values()), "CONTACT_SOURCE")
    publisher = "\n".join(["사업자 및 문의처", "상호 · " + office[0], "대표자 · " + office[2],
                           "사업자등록번호 · " + office[1], "사업장 소재지 · " + office[3],
                           NOT_REGISTERED, "고객센터·개인정보 문의 · " + contact])
    return contact, publisher


def render(source, day):
    date_checked(day)
    contact, publisher = identity(source)
    day_line = f"공고일 {day} · 시행일 {day}"
    t, n, p, m = (source[k] for k in FILES)

    # Keep the supplied common terms, their numbering and the paid-only distinctions.
    terms = t[1:2] + [day_line, "", publisher] + t[4:14] + [
        "8. " + CLOSE + " 정식 서비스에서 이용하려면 다시 가입해야 하며 자동으로 유료 전환되지 않습니다.",
        "9. " + ADS + " " + ALERTS,
        "10. 가입과 로그인은 이메일로 진행합니다. 가오픈 기간에는 소셜 로그인을 제공하지 않습니다. " + NO_PHONE,
        "11. 개인정보의 처리 목적과 보유기간은 서비스 화면의 ‘개인정보처리방침’에서 확인할 수 있습니다.",
    ] + t[14:276] + [
        "5. 회사는 서비스 화면에서 상호, 대표자, 주소, 사업자등록번호와 고객센터 연락처를 안내합니다. "
        "가오픈 현재 통신판매업 신고번호는 없습니다.",
    ] + t[277:291] + [
        "2. " + ADS + " " + ALERTS + " 이용자는 광고 수신 설정을 언제든지 바꿀 수 있습니다.",
    ] + t[292:318] + [
        "회원 유형, 이메일, 닉네임, 비밀번호의 해시값, 개인 전화번호, 가입 동의 기록",
    ] + t[319:352] + [f"본 약관은 {day}부터 시행합니다."]

    notice = n[1:2] + [day_line] + n[3:18] + ["8. " + NOT_REGISTERED, "", CLOSE, PASSES] + n[18:25] + n[26:62] + [
        "6. 선택 수신 설정 관리",
        "· 광고 이메일 수신 설정의 저장·변경·철회 기능을 확인합니다. " + ADS,
    ] + n[66:72] + [
        "· 개인 전화번호는 회원가입에 필요한 항목입니다. " + NO_PHONE,
    ] + n[73:76] + [
        "2. 소셜 로그인",
        "· 가오픈에서는 소셜 로그인을 제공하지 않으며 소셜 계정 정보를 수집하지 않습니다.",
    ] + n[84:125] + [
        "· 접속 IP는 부정 이용 방지와 요청 횟수 제한에 사용합니다. 웹 접근 기록에는 시각·요청 방식·응답 상태·전송량·처리시간을 남깁니다.",
        "· 탈퇴나 가오픈 종료로 파기한 계정의 재사용을 막기 위해 임의의 시험 식별값으로 만든 대조값을 별도 대장에 기록합니다.",
    ] + n[126:133] + ["5. 서비스 이용 과정에서 자동으로 생성·수집하는 방법",
                     "6. 결제 시험과 관련하여 결제사에서 처리 결과를 제공받는 방법"] + n[136:138] + [
        n[138].split(" [")[0],
        "1. 회원정보",
        "· 회원 확인, 로그인, 계정 관리에 필요한 정보에는 위 가오픈 기준을 적용합니다.",
        "2. 소셜 로그인 연동정보",
        "· 가오픈에서는 처리하지 않습니다.",
    ] + n[145:158] + [n[158].split(" [")[0]] + n[159:161] + [n[161].split(" [")[0]] + n[162:164] + [
        "· 가오픈 문의에 대해서는 내부 확인과 답변에 필요한 동안만 처리하며 위 가오픈 기준을 넘지 않습니다.",
    ] + n[165:167] + [
        "· 광고 수신 설정 및 변경 기록은 설정을 확인하기 위해 위 가오픈 기준 내에서 관리합니다. " + ADS,
        "· 선택을 철회하면 수신 설정에 반영합니다. 기존 설정은 정식 서비스로 이관하지 않습니다.",
    ] + n[170:171] + [
        "· 접속·보안 기록 중 시험 개인정보에는 위 가오픈 기준을 적용합니다. 기록마다 보관 목적을 구분하고 목적이 끝나면 파기합니다.",
    ] + n[172:174] + [n[174].split(" [")[0]] + n[175:187] + [
        "· 신청·심사, 가입 및 동의 확인, 문의 답변과 첨부자료 처리에도 위 가오픈 기준을 적용합니다.",
    ] + n[188:191] + [
        "2. " + ERASURE + " 개인정보 삭제와 계정 이용 중단은 별개입니다.",
    ] + n[192:196] + [
        "7. " + BACKUPS,
        "8. 외부 결제 시험 처리 결과를 확인하지 못한 때에는 해당 시험 기록을 일반 서비스에서 차단하고 확인 후 파기합니다.",
    ] + n[197:199] + [
        "1. " + ADS,
        "2. " + ALERTS,
        "3. 회원 탈퇴 후 별도로 보관하는 기록은 보관 목적 외에 이용하지 않습니다.",
    ] + n[204:221] + [
        "제9조 개인정보 처리의 위탁과 외부 서비스 이용",
        n[222], n[223], n[224],
        "· 네이버클라우드 주식회사(SENS) — 수신 이메일 주소와 발송 내용을 처리해 이메일 인증, 비밀번호 재설정, 거래·서비스 안내와 운영 알림을 전달합니다.",
        "· Google Gmail — 공식 문의용 메일함으로 사용합니다. 직접 보낸 문의의 발신 주소·내용·첨부파일과 운영 알림을 수신합니다.",
        n[226], n[229].replace("2. ", "1. ", 1), n[230].replace("3. ", "2. ", 1),
    ] + n[232:234] + [
        "가오픈은 이메일 가입과 로그인을 지원합니다. 소셜 로그인과 외부 회원 계정 연동은 제공하지 않습니다.",
    ] + n[242:252] + [
        "1. " + ADS,
        "2. 동의하지 않아도 가입하고 서비스를 이용할 수 있습니다. 프로필의 광고 이메일 수신 설정에서 언제든 철회할 수 있습니다.",
        "3. " + ALERTS,
    ] + n[257:266] + ["7. 회원탈퇴 요청"] + n[268:272] + [
        "회사는 회원과 관리자 권한을 구분하고 전송 구간을 암호화합니다. 비밀번호는 해시값으로 저장합니다.",
        "복원 과정에서는 제6조의 파기 대장과 대조해 탈퇴한 회원의 정보가 되살아나지 않게 합니다.",
    ] + n[282:305] + [day_line]

    privacy = p[1:2] + [day_line] + p[3:18] + [
        "가입 동의 기록에도 같은 기준을 적용합니다. " + BACKUPS,
        CLOSE + " " + PASSES,
    ] + p[19:23] + [
        "별도 선택 사항",
        NO_PHONE + " 광고 이메일 수신은 별도 선택 사항입니다. " + ADS,
        "", p[27],
    ]

    marketing = m[1:2] + [day_line, "", "1. 목적과 제공 방법", ADS,
        "음원·상품·행사에 관한 광고 이메일 수신 설정을 시험하는 선택 사항입니다. "
        "수신을 선택해도 실제 광고 대상 명단에 사용하거나 정식 서비스에 동의를 넘기지 않습니다.",
        "", "2. 이용 항목",
        "회원번호, 이메일, 수신 설정과 변경 시각·버전을 이용해 선택과 철회 내용을 확인합니다.",
        "", "3. 이용 기간",
        "철회하면 수신 설정을 변경합니다. " + ERASURE,
        "", "4. 거부와 철회",
        "동의하지 않아도 회원가입과 기본 서비스 이용에 불이익이 없습니다. 프로필의 광고 이메일 수신 설정에서 언제든 철회할 수 있습니다.",
        ALERTS, "", m[18]]

    docs = dict(terms=terms, notice=notice, privacy=privacy, marketing=marketing)
    bodies = {key: ("\n".join(lines).strip() + "\n").encode("utf-8") for key, lines in docs.items()}
    labels = {key: "b2-" + key + "-" + day.replace("-", "") + "-1" for key in bind.FIELDS}
    manifest = bind.review(bodies, labels, contact=contact, effective=day, valid_days=0)
    return bodies, labels, manifest


STYLE = """
:root { color-scheme:light dark; --paper:#fff; --ink:#1e2935; --line:#dbe5e1; --accent:#006252 }
@media(prefers-color-scheme:dark) {
  :root { --paper:#101824; --ink:#e5ebf1; --line:#2a3b46; --accent:#56dbb8 }
}
body { margin:auto; max-width:52rem; background:var(--paper); color:var(--ink);
  font:1rem/1.8 system-ui,sans-serif; padding:1.5rem clamp(1rem,4vw,3rem) 3rem }
nav { display:flex; flex-wrap:wrap; gap:.6rem 1rem; border-bottom:1px solid var(--line);
  padding-bottom:1rem; align-items:center }
a { color:var(--accent); text-underline-offset:.22rem }
a:first-child { margin-inline-end:auto; font-weight:750 }
h1 { font-size:clamp(1.45rem,5vw,2rem); line-height:1.35; margin:2rem 0 .75rem }
pre { white-space:pre-wrap; overflow-wrap:anywhere; word-break:keep-all; font:inherit }
footer { border-top:1px solid var(--line); padding-top:1rem }
@media print { nav, footer { display:none } body { background:#fff; color:#000 } }
""".strip()


def page(key: str, raw: bytes) -> bytes:
    title = TITLES[key]
    section = ' id="business"' if key == "terms" else ""
    body = html.escape(raw.decode("utf-8"), quote=True)
    sibling = "notice" if key == "terms" else "terms"
    route = "/trial/" + WEB[sibling].removesuffix(".html")
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta name="robots" content="noindex,nofollow">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{title} | AT.M</title>
<style>{STYLE}</style>
</head>
<body id="top">
<nav aria-label="서비스 및 정책"><a href="/">AT.M 홈</a><a href="{route}">{TITLES[sibling]}</a></nav>
<main{section}><h1>{title}</h1><pre id="policy-text">{body}</pre></main>
<footer><a href="#top">맨 위로</a></footer>
</body>
</html>
""".encode("utf-8")


class ReadBody(HTMLParser):
    """Recover exact text and reject any markup inside it."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.chunks = []
        self.inside = False
        self.seen = False

    def handle_starttag(self, tag, attrs):
        require(not self.inside and tag in {
            "html", "head", "meta", "style", "title", "body", "nav", "a", "main", "h1",
            "pre", "footer"}, "UNEXPECTED_HTML")
        for name, value in attrs:
            require(name in {"lang", "charset", "name", "content", "http-equiv", "id",
                             "aria-label", "href"}, "UNEXPECTED_ATTRIBUTE")
            if name == "href":
                require(value in {"/", "/trial/terms", "/trial/privacy", "#top"}, "EXTERNAL_LINK")
        if tag == "pre":
            require(not self.seen and attrs == [("id", "policy-text")], "HTML_ROLE")
            self.inside = self.seen = True

    def handle_endtag(self, tag):
        if self.inside:
            require(tag == "pre", "NESTED_HTML")
            self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.chunks.append(data)


def verify_page(key: str, raw: bytes, rendered: bytes) -> None:
    require(page(key, raw) == rendered, "TEMPLATE_DRIFT")
    parser = ReadBody()
    parser.feed(rendered.decode("utf-8"))
    parser.close()
    require(parser.seen and not parser.inside and "".join(parser.chunks).encode("utf-8") == raw,
            "HTML_TEXT_DRIFT")


def make(raw: bytes, day: str):
    """Return private bytes and metadata for review only. No process environment is modified."""
    source = private_sources(raw)
    bodies, labels, manifest = render(source, day)
    pages = {k: page(k, bodies[k]) for k in WEB}
    for key, rendered in pages.items():
        verify_page(key, bodies[key], rendered)
    report = dict(state="REVIEW_ONLY", day=date_checked(day), input_sha256=SHA, labels=labels,
                  manifest=manifest, requires_review=STOP_BEFORE_RELEASE,
                  html={name: fingerprint(pages[k]) for k, name in WEB.items()},
                  utf8_bytes={k: len(v) for k, v in bodies.items()},
                  characters={k: len(v.decode("utf-8")) for k, v in bodies.items()})
    output = {FILES[k]: result for k, result in bodies.items()}
    output.update({"public/" + WEB[k]: result for k, result in pages.items()})
    output["review.json"] = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode("utf-8")
    return output


def write(day: str) -> Path:
    require(INPUT.resolve() == INPUT and AREA.resolve() == AREA, "PRIVATE_PATH")
    output = make(INPUT.read_bytes(), day)
    AREA.mkdir(mode=0o700, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="review-", dir=AREA))
    (folder / "public").mkdir(mode=0o700)
    for rel, data in output.items():
        target = folder / rel
        with target.open("xb") as f:
            f.write(data)
        require(target.read_bytes() == data, "WRITE_MISMATCH")
    return folder


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="Local review only. The date is hypothetical until opening.")
    cli.add_argument("--effective", required=True, help="Candidate opening day in KST, YYYY-MM-DD")
    args = cli.parse_args()
    try:
        print("REVIEW_ONLY", write(args.effective).name)
    except Hold as ex:
        raise SystemExit("Held: " + str(ex)) from None
    except (OSError, UnicodeError, ValueError, zipfile.BadZipFile):
        raise SystemExit("Held: cannot read input or write review output") from None

