---
version: 1.0
last_updated: 2026-12-23
project: ATS
owner: CR
category: work-summary
status: confirmed
dependencies:
  - path: REQ-20261223-ATS-004.md
    reason: Selective source preservation
  - path: ../agent/WI-20261223-ATS-037-evidence-pack.md
    reason: Independent review evidence
---

# WI-20261223-ATS-037 · Git 복구 자료 독립 검토

2026년 12월 23일 Windows에서 공개 후보를 검토했습니다. 기준 커밋에서 로컬 파일 81개를 가리키던 링크 223건을 모두 대조했습니다. 16건은 원래 경로의 파일로 연결되고, 나머지 207건은 공개 요약으로 연결됩니다.

이와 별개로 예전 영수증 시험 폴더를 가리키는 링크 하나가 남아 있었습니다. [해당 문서](../agent/WI-20261222-ATS-002-evidence-pack.md#L55)에서 이 링크만 [공개 안내](../../scripts/validation/offline-rehearsals.md#scope-of-reconstruction)로 변경했습니다. 공용 제외 규칙에 해당하는 140개와 이 PC에서만 제외한 757개는 원본이 모두 남아 있고 공개 후보에 포함되지 않았습니다.

깨끗한 복제본에서 모니터 의존 파일 13개의 해시가 모두 일치했습니다. 합성 테스트 51건과 음원 요청 한도·중단 검사가 통과했습니다. 이 테스트는 [QA 검증](WI-20261223-ATS-036-summary.md)과 겹칩니다.

예약과 가오픈 접근 제한, 원본 다운로드 차단은 그대로 유지했습니다. 실제 백업 성공, 복원, 메일 발송과 결제는 이번 검토에서 확인하지 않았습니다. 최종 게시 대상에는 추가로 고친 링크도 포함해 대조해야 합니다.

[독립 검토 근거](../agent/WI-20261223-ATS-037-evidence-pack.md) · [승인 범위](REQ-20261223-ATS-004.md)
