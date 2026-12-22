"""WI016. In-memory review of synthetic B2 sources only. No release manifest."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prepare
from bind import fingerprint, require

ARTICLE = "제9조 개인정보 처리의 위탁과 외부 서비스 이용"
LEGACY = "· 네이버클라우드 주식회사(SENS) — 수신 이메일 주소와 발송 내용을 처리해 이메일 인증, 비밀번호 재설정, 거래·서비스 안내와 운영 알림을 전달합니다."
PROPOSED = "· 엔에이치엔클라우드 주식회사(NHN Cloud Email) — 이메일 발송을 위탁합니다. 수신 이메일 주소와 발송 내용(제목·본문)을 처리하여 이메일 인증, 비밀번호 재설정, 거래·서비스 안내와 운영 알림을 전달합니다."
DRAFT = "비공개 검토본 · 게시 금지"
PC_DISCLOSURE = DRAFT + """
⑮ PC 판매 시험 참여 안내
지정된 성인 한 분의 이메일 주소와 발송 내용(제목·본문)을 엔에이치엔클라우드 주식회사(NHN Cloud Email)에 맡겨 가입 인증 메일 1통을 보냅니다. 인증을 마치고 토스페이먼츠 TEST에서 개인 스탠다드 월 9,900원 주문 승인이 확인되면 결제 성공 안내 1통을 보냅니다. 실제 청구나 자동 갱신은 진행하지 않습니다.
광고, 재발송, 비밀번호 재설정, 운영 경보는 이 시험에서 보내지 않습니다. 참여를 원하지 않으면 시험을 진행하지 않습니다. 시험 결과를 대조한 뒤 시험 연락처와 인증 자료를 삭제하고 결과는 개인을 식별할 수 없는 형태로만 남길 계획입니다.
"""


def render_review(source, day):
    """day is a synthetic rendering input. Output omits the supplied dates."""
    bodies, _, manifest = prepare.render(source, day)
    lines = bodies["notice"].decode("utf-8").splitlines()
    require(lines.count(ARTICLE) == lines.count(LEGACY) == 1
            and lines.index(LEGACY) == lines.index(ARTICLE) + 4, "ARTICLE_DRIFT")
    lines[lines.index(LEGACY)] = PROPOSED
    dates = f"공고일 {day} · 시행일 {day}"
    require(lines.count(dates) == 2, "DATE_DRIFT")
    notice = DRAFT + "\n" + "\n".join(
        "공고일·시행일 미정" if line == dates else line for line in lines) + "\n"
    require(day not in notice and notice.count("NHN Cloud Email") == 1
            and notice.count("엔에이치엔클라우드") == 1, "NOTICE_DRIFT")
    for text in [notice, *(v.decode("utf-8") for k, v in bodies.items() if k != "notice")]:
        require("sens" not in text.casefold() and "네이버클라우드" not in text, "LEGACY_REFERENCE")
    raw = notice.encode("utf-8")
    page = prepare.page("notice", raw)
    prepare.verify_page("notice", raw, page)
    return dict(state="REVIEW_ONLY", notice=raw, html=page, pc=PC_DISCLOSURE.encode("utf-8"),
                previous_sha256=manifest["notice_sha256"], notice_sha256=fingerprint(raw),
                holds=tuple(prepare.STOP_BEFORE_RELEASE))
