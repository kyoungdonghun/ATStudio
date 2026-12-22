---
version: 1.0
last_updated: 2026-12-22
project: ATS
owner: docops
category: evidence
status: complete
---

# Evidence Pack for WI-20261222-ATS-013

## Summary

Docops created and checked a Korean one-page NHN Cloud account request for the AT.M operator on 2026-12-22 KST. Local Windows worktree on `main` at `207627434fa350a8908f9d4eb02d1115a9ce9496`, with unrelated changes preserved.

## Scope and completion

- [x] Page 1 distinguishes existing operator-managed accounts from new business enrollment and requests personal completion of verification and login.
- [x] The menu check is optional. The stop notice covers billing, payment methods, project creation, activation, test email, DNS and the existing service. The reply requests only completion or the blocked step.
- [x] Checked Korean glyphs, page layout, extracted text and both link targets. Preserved the October original.

## Injected references

The [handoff](WI-20261222-ATS-013-handoff.md) assigns docops a client document under `.claude/config/context-injection-rules.json` with Tier 0 required and Tiers 1 and 2 supplied by MA.

| Tier | Inputs | Purpose |
|---|---|---|
| 0 | `docs/standards/core-principles.md`, `docs/standards/documentation-standards.md`, `docs/standards/development-standards.md`, `docs/standards/glossary.md` | Scope, language, terminology and traceability |
| 1 | `docs/policies/security-policy.md`, `docs/policies/quality-gates.md` | No sensitive information or operational changes |
| 2 | `docs/index.md`, [approved request](../user/REQ-20261222-ATS-005.md), [migration design](../user/WI-20261222-ATS-003-summary.md) | Account preparation only |
| 2 | [Original PDF](../user/client/ATStudio_signup_guide.pdf), page 1 | Existing business email and operator voice |
| Public | [Homepage](https://www.nhncloud.com/kr), [account quickstart](https://docs.nhncloud.com/ko/quickstarts/ko/create-account/) | MA-verified public registration route and Korean individual example |

## Evidence pointers

- [Client PDF](../../output/pdf/ATStudio_NHN_Cloud_가입_요청_안내.pdf), page 1, sections 01 to 03. 112,160 bytes. SHA-256 `331679997C853F8A6C77AB5D1C49BFD9CD68F9617743D8D0F4282EE8AE71C44E`.
- [User summary](../user/WI-20261222-ATS-013-summary.md) and this pack complete the file set.
- Original PDF SHA-256 before and after generation was `9BB85EECFC4FD77FC5980ECC4EBDF21DB8C5A72A1E933A61ABE0ABCC6CB45774`.

## Commands and tests

ReportLab 4.4.10 generated the page. Its viewer preference required a string value for DisplayDocTitle. The initial Boolean value stopped generation before export. The corrected draft rendered successfully. After clarifying the personal-account example and reply instructions, docops checked the final version using Poppler and pypdf 6.21.4. Reproduce from the repository root in PowerShell.

```powershell
$pdf = 'output/pdf/ATStudio_NHN_Cloud_가입_요청_안내.pdf'
$py = "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
Get-FileHash -Algorithm SHA256 -LiteralPath $pdf,'deliverables/user/client/ATStudio_signup_guide.pdf'
pdftoppm.exe -png -singlefile -r 125 $pdf "$env:TEMP/WI-20261222-ATS-013-review"
@'
import sys
from pypdf import PdfReader
r = PdfReader(sys.argv[1])
assert len(r.pages) == 1
p = r.pages[0]
assert (round(p.mediabox.width, 1), round(p.mediabox.height, 1)) == (595.3, 841.9)
t = p.extract_text()
assert len(t.splitlines()) == 31
assert all(x in t for x in ['계정이 있다면', '계정이 없다면', '개인 회원 예시', '이메일 인증과 본인 확인', '결제수단 등록', '로그인 완료'])
assert [a.get_object()['/A']['/URI'] for a in p['/Annots']] == [
    'https://www.nhncloud.com/kr',
    'https://docs.nhncloud.com/ko/quickstarts/ko/create-account/']
assert all('/ToUnicode' in f.get_object() and '/FontFile2' in f.get_object()['/FontDescriptor'] for f in p['/Resources']['/Font'].values())
'@ | & $py -X utf8 - $pdf
```

- PASS. One A4 page. All 31 drawn strings appeared in the extracted text, with all three TrueType subsets embedded and mapped to Unicode. Both URI annotations matched the approved URLs.
- PASS. Inspected the full page at 125 dpi. Korean text, arrows, underlines, the stop notice and footer were legible and within bounds. The final render matched the reviewed image byte for byte.

## Risks and rollback

The public quickstart illustrates individual membership. Exact business onboarding screens and menu visibility can vary. No live account, physical print or device test was conducted. No file was sent externally. Withhold the new PDF to roll back. The handoff lists no downstream WI.
