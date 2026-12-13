"""Offline B2 policy binding. No filesystem writes, contact defaults or network.

The operator supplies four finalized UTF-8 bodies and an independently approved
commitment. The full notice must be published and tested separately.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date

FIELDS = {"terms": "TERMS_OF_SERVICE", "privacy": "PRIVACY_COLLECTION_AND_USE",
          "marketing": "MARKETING"}
KEYS = (*FIELDS, "notice")
PREFIX = "APP_CONSENT_POLICY_"
STOPS = ("비공개 검토본", "게시 전 ·", "확정 필요", "미확정 항목", "검토 필요",
         "운영검토-내부용", "정식 판매 결제 화면 대조용", "Local terms fixture",
         "Local privacy fixture", "Local marketing fixture", "${", "#{", "\ufeff", "\ufffd")
TOPICS = {
    "terms": ("이용약관", "가오픈", "내부 확인", "외부 게시", "납품", "광고", "정식 이용권",
              "TEST", "가오픈 종료", "탈퇴", "만료일", "Content ID"),
    "privacy": ("수집", "이용", "목적", "회원", "이메일", "만 14세", "보유", "거부",
                "탈퇴", "가오픈 종료", "파기", "다시 가입"),
    "marketing": ("선택", "광고", "이메일", "목적", "철회", "거부", "탈퇴", "가오픈 종료"),
    "notice": ("개인정보처리방침", "가오픈", "파기", "제공", "위탁", "Content ID", "공고일", "시행일"),
}


class Hold(ValueError):
    """Short diagnostic codes only. Never interpolate policy contents."""


def require(ok: bool, code: str) -> None:
    if not ok:
        raise Hold(code)


def fingerprint(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def review(bodies: dict[str, bytes], labels: dict[str, str], *, contact: str,
           effective: str, valid_days: int) -> dict:
    """Return a proposed manifest. A digest alone cannot confer approval."""
    require(type(bodies) is dict and set(bodies) == set(KEYS)
            and type(labels) is dict and set(labels) == set(FIELDS), "DOCUMENT_SET")
    require(type(contact) is str and re.fullmatch(
        r"[A-Za-z0-9._+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", contact), "CONTACT")
    require(type(valid_days) is int and 0 <= valid_days <= 36500, "MARKETING_DAYS")
    try:
        require(type(effective) is str and date.fromisoformat(effective).isoformat() == effective, "DATE")
    except ValueError:
        raise Hold("DATE") from None
    versions = {}
    for key in KEYS:
        raw = bodies[key]
        require(type(raw) is bytes and 0 < len(raw) <= 98304, "SIZE")
        try:
            body = raw.decode("utf-8")
        except UnicodeDecodeError:
            raise Hold("UTF8") from None
        require(not any(ord(c) < 32 and c != "\n" for c in body)
                and not any(marker in body for marker in STOPS), "DRAFT_OR_CONTROL")
        require(set(re.findall(r"[A-Za-z0-9._+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", body))
                == {contact}, "CONTACT_DRIFT")
        require(all(part in body for part in TOPICS[key]), "DOCUMENT_ROLE")
        if key in ("notice", "terms"):
            require(effective in body, "EFFECTIVE_DATE_DRIFT")
        if key == "marketing" and valid_days:
            require(re.search(r"(?<![0-9])" + str(valid_days) + "일", body), "TERM_DRIFT")
        if key in FIELDS:
            label = labels[key]
            require(type(label) is str and re.fullmatch(r"[A-Za-z0-9._-]{1,35}", label), "LABEL")
            versions[key] = label + "@" + fingerprint(raw)
    result = dict(versions=versions, notice_sha256=fingerprint(bodies["notice"]),
                  effective=effective, marketing_valid_days=valid_days)
    canonical = json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
    return dict(result, digest=fingerprint(canonical))


def bind(bodies: dict[str, bytes], labels: dict[str, str], *, approved_digest: str,
         contact: str, effective: str, valid_days: int) -> dict[str, str]:
    """Return private environment values, never a shell command or a log."""
    manifest = review(bodies, labels, contact=contact, effective=effective, valid_days=valid_days)
    require(approved_digest == manifest["digest"], "UNAPPROVED_OR_CHANGED")
    result = {PREFIX + "BIND_AT_SIGNUP": "true", PREFIX + "MARKETING_VALID_DAYS": str(valid_days)}
    for key, name in FIELDS.items():
        result[PREFIX + name + "_TEXT"] = bodies[key].decode("utf-8")
        result[PREFIX + name + "_VERSION"] = labels[key]
    return result


def verify_public(manifest: dict, policies: dict, notice: bytes) -> None:
    """Compare the live signupPolicies object and the separate plain notice."""
    require(type(manifest) is dict and set(manifest) == {
        "versions", "notice_sha256", "effective", "marketing_valid_days", "digest"}
        and type(manifest["versions"]) is dict and set(manifest["versions"]) == set(FIELDS),
        "MANIFEST")
    canonical = json.dumps({k: v for k, v in manifest.items() if k != "digest"},
                           sort_keys=True, separators=(",", ":")).encode()
    require(fingerprint(canonical) == manifest["digest"], "MANIFEST_DRIFT")
    require(type(policies) is dict and set(policies) == set(FIELDS), "PUBLIC_DOCUMENT_SET")
    for key, expected in manifest["versions"].items():
        document = policies[key]
        require(type(document) is dict and set(document) == {"version", "text"}
                and document["version"] == expected and type(document["text"]) is str
                and fingerprint(document["text"].encode()) == expected.split("@")[1], "PUBLIC_DRIFT")
    require(type(notice) is bytes and fingerprint(notice) == manifest["notice_sha256"], "NOTICE_DRIFT")
