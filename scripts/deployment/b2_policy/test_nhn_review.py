"""Synthetic only. Never open the private WI007 input."""
import unittest

import nhn_review as draft
import bind
import prepare

DAY = "2099-01-01"
CONTACT = "review@example.invalid"


def fixture():
    docs = {}
    for key, size in zip(prepare.FILES, (352, 305, 27, 18)):
        docs[key] = [""] * (size + 1)
        docs[key][1] = " ".join((*bind.TOPICS[key], CONTACT))
    docs["notice"][12:16] = ["항목: 합성"] * 4
    docs["notice"][224] = "기타 위탁사"
    return docs


class Review(unittest.TestCase):
    def test_notice(self):
        source = fixture()
        bodies, labels, original = prepare.render(source, DAY)
        review = draft.render_review(source, DAY)
        self.assertEqual(review["state"], "REVIEW_ONLY")
        self.assertEqual(review["previous_sha256"], original["notice_sha256"])
        self.assertNotEqual(review["notice_sha256"], original["notice_sha256"])
        self.assertEqual(tuple(prepare.STOP_BEFORE_RELEASE), review["holds"])
        text = review["notice"].decode()
        self.assertIn("기타 위탁사", text)
        self.assertIn("Google Gmail", text)
        self.assertIn(draft.PROPOSED, text)
        self.assertNotIn(DAY, text)
        self.assertNotIn("SENS", text)
        prepare.verify_page("notice", review["notice"], review["html"])
        with self.assertRaisesRegex(bind.Hold, "DRAFT_OR_CONTROL"):
            bind.review(dict(bodies, notice=review["notice"]), labels, contact=CONTACT,
                        effective=DAY, valid_days=0)

    def test_separate_pc(self):
        review = draft.render_review(fixture(), DAY)
        self.assertNotIn("⑮", review["notice"].decode())
        pc = review["pc"].decode()
        for token in ("비공개 검토본", "⑮", "NHN Cloud Email", "성인 한 분", "TEST", "9,900원",
                      "가입 인증 메일 1통", "결제 성공 안내 1통", "자동 갱신", "삭제"):
            self.assertIn(token, pc)
        self.assertNotIn("SENS", pc)

    def test_drift(self):
        for key, value in (("notice", draft.LEGACY), ("notice", draft.ARTICLE),
                           ("notice", "NHN Cloud Email"), ("terms", "sens"),
                           ("privacy", "네이버클라우드"), ("marketing", "SENS")):
            source = fixture()
            source[key][18 if key == "marketing" else 5] = value
            with self.subTest(key=key, value=value), self.assertRaises(bind.Hold):
                draft.render_review(source, DAY)


if __name__ == "__main__":
    unittest.main()
