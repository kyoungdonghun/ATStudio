"""WI043. No raw values or personal details in assertions or logs."""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bind
import prepare


class Safety(unittest.TestCase):
    def test_wrong_input(self):
        with self.assertRaises(bind.Hold):
            prepare.make(b"not the approved private archive", "2026-12-13")

    def test_explicit_date(self):
        for bad in ("", "2026-02-29", "20261213", "2026-12-13T00:00", True, None):
            with self.assertRaises(bind.Hold):
                prepare.date_checked(bad)
        self.assertEqual(prepare.date_checked("2028-02-29"), "2028-02-29")

    def test_output_encodes_literal_text_without_loaders(self):
        body = """한글, <script>alert(1)</script> &amp; &#49;
        </pre><img src="http://example.invalid"> ' " "🌿"
""".encode()
        for key in prepare.WEB:
            page = prepare.page(key, body)
            prepare.verify_page(key, body, page)
            self.assertFalse(b"<script" in page or b"<img" in page)
            self.assertTrue(b"default-src 'none'" in page and b"no-referrer" in page)
            with self.assertRaises(bind.Hold):
                prepare.verify_page(key, body, page.replace(b"<title>", b"<script>"))

    def test_reader_rejects_external_navigation_and_embedded_markup(self):
        for bad in ('<a href="https://example.invalid">', '<a onclick="bad()">',
                    '<pre id="policy-text"><i>hi</i></pre>', '<script src="other"></script>',
                    '<pre id="policy-text">a</pre><pre id="policy-text">b</pre>'):
            with self.assertRaises(bind.Hold):
                prepare.ReadBody().feed(bad)


@unittest.skipUnless(prepare.INPUT.is_file(), "private WI007 input unavailable")
class PrivateReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = prepare.INPUT.read_bytes()
        cls.lines = prepare.private_sources(cls.source)
        cls.output = prepare.make(cls.source, "2026-12-13")
        cls.report = json.loads(cls.output["review.json"])
        cls.bodies = {k: cls.output[path] for k, path in prepare.FILES.items()}
        cls.texts = {k: body.decode() for k, body in cls.bodies.items()}

    def test_input_integrity(self):
        self.assertEqual(bind.fingerprint(self.source), prepare.SHA)
        self.assertTrue(self.source == prepare.INPUT.read_bytes())
        for raw in (self.source[:-1], b"!" + self.source[1:]):
            with self.assertRaises(bind.Hold):
                prepare.make(raw, "2026-12-13")

    def test_release_hold_and_split(self):
        self.assertEqual(set(self.output),
                         {"01-terms.txt", "02-notice.txt", "03-privacy.txt", "04-marketing.txt",
                          "public/terms.html", "public/privacy.html", "review.json"})
        self.assertEqual(self.report["state"], "REVIEW_ONLY")
        self.assertTrue(self.report["requires_review"])
        self.assertFalse("approved_digest" in self.report)
        self.assertEqual(self.report["manifest"]["marketing_valid_days"], 0)
        for key in prepare.WEB:
            html = self.output["public/" + prepare.WEB[key]]
            prepare.verify_page(key, self.bodies[key], html)
            self.assertEqual(html.count(b'id="business"'), int(key == "terms"))
            self.assertTrue(bind.fingerprint(html) == self.report["html"][prepare.WEB[key]])
            self.assertFalse(any(s in html for s in (b"<script", b"<link ", b"<iframe", b"<img ")))
        for key, raw in self.bodies.items():
            self.assertEqual(len(raw), self.report["utf8_bytes"][key])
            self.assertEqual(len(raw.decode()), self.report["characters"][key])

    def test_approved_fields_and_only_single_address(self):
        contact, _ = prepare.identity(self.lines)
        for k, text in self.texts.items():
            addresses = set(re.findall(r"[A-Za-z0-9._+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text))
            self.assertTrue(addresses == {contact})
            if k in prepare.WEB:
                self.assertTrue(prepare.NOT_REGISTERED in text or "통신판매업 신고번호는 없습니다" in text)
            for line in self.lines["notice"][12:16]:
                field = line.split(":", 1)[1].strip()
                if k in prepare.WEB:
                    self.assertTrue(field in text)
                elif line == self.lines["notice"][13] or line == self.lines["notice"][15]:
                    self.assertTrue(field not in text)
        self.assertFalse(contact.encode() in self.output["review.json"])

    def test_user_decisions_and_original_clauses(self):
        t, n, p, m = (self.texts[k] for k in prepare.FILES)
        self.assertTrue(all(prepare.ADS in text for text in (t, n, p, m)))
        self.assertTrue(all(prepare.NO_PHONE in text and prepare.CLOSE in text for text in (t, n, p)))
        self.assertTrue(all("모든 이용자에게 미리" in text and "수신 가능한 이메일" in text
                            and "메일을 받을 수 없는 시험 계정에는 사이트 공지" in text for text in (t, n, p)))
        self.assertTrue(all("시험 개인정보" in text and "가오픈 종료" in text for text in (t, n, p, m)))
        self.assertTrue(all("만 14세" in text for text in (t, n, p)))
        self.assertTrue(all("정식" in text and "다시 가입" in text for text in (t, n, p)))
        self.assertTrue(all(token in n for token in ("토스페이먼츠", "iwinv", "SENS", "Gmail",
                                                    "부정 이용", "시험 식별값", "파기 대장")))
        self.assertTrue(all(token in t for token in ("외부 게시·납품·광고", "내부 확인",
                                                    "기존 지인", "원래 만료일", "Content ID")))
        self.assertTrue(all(token in m for token in ("철회", "거부", "프로필", "정식 서비스")))
        self.assertTrue(all(line in t for line in self.lines["terms"][120:131]))
        self.assertTrue(all(line in t for line in self.lines["terms"][254:268]))
        self.assertEqual(re.findall(r"^제\s*(\d+)조", t, re.M),
                         [str(x) for x in [*range(1,21), 20, *range(21,31)]])
        self.assertEqual(re.findall(r"^제\s*(\d+)조", n, re.M), [str(x) for x in range(1,18)])

    def test_absent_draft_or_disallowed_claims(self):
        for text in self.texts.values():
            self.assertFalse(any(x in text for x in (*bind.STOPS, "게시 전", "미확정", "선택 입력한 회사",
                              "내부용", "운영검토", "정식판매-결제전확인", "전화번호는 선택",
                              "로그는 7일", "보관기간 7일", "백업은 7일", "이니시스",
                              "선택에 동의한 경우에만 발송", "확정하여 반영")))

    def test_deterministic_version_pins_and_exact_binding(self):
        self.assertTrue(self.output == prepare.make(self.source, "2026-12-13"))
        later = prepare.make(self.source, "2026-12-14")
        self.assertTrue(all(v != later[k] for k, v in self.output.items()))
        contact, _ = prepare.identity(self.lines)
        manifest = self.report["manifest"]
        common = dict(labels=self.report["labels"], valid_days=0,
                      effective=self.report["day"], contact=contact)
        # In-memory dry run only. No environment or authorization is persisted.
        env = bind.bind(self.bodies, **common, approved_digest=manifest["digest"])
        self.assertTrue(len(env) == 8)
        caps = {}
        for k, prefix in bind.FIELDS.items():
            name = bind.PREFIX + prefix
            text = env[name + "_TEXT"]
            version = env[name + "_VERSION"] + "@" + bind.fingerprint(text.encode())
            self.assertTrue(text == self.texts[k])
            caps[k] = {"text": text, "version": version}
        bind.verify_public(manifest, caps, self.bodies["notice"])
        with self.assertRaises(bind.Hold):
            bind.bind(self.bodies, **common, approved_digest="")
        with self.assertRaises(bind.Hold):
            bind.bind(self.bodies, **common, approved_digest=json.loads(later["review.json"])["manifest"]["digest"])
        with self.assertRaises(bind.Hold):
            bind.bind({**self.bodies, "terms": self.bodies["terms"] + b"\n"}, **common,
                      approved_digest=manifest["digest"])


if __name__ == "__main__":
    unittest.main()
