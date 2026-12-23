---
version: 1.0
last_updated: 2026-12-23
project: ATS
owner: qa
category: work-summary
status: confirmed
dependencies:
  - path: REQ-20261223-ATS-004.md
    reason: Approved reconstruction checks
  - path: ../agent/WI-20261223-ATS-036-evidence-pack.md
    reason: Checkout identity and offline results
---

# WI-20261223-ATS-036 · 임시 Git 복제본 검증

2026년 12월 23일 KST에 Windows 11에서 기준 커밋 `30fc895`에 변경 파일 39개를 반영한 임시 복제본을 검사했습니다. **일반·B2 TEST용 JAR 빌드와 Python 모의 테스트 75건이 모두 통과했습니다.** 로컬에 저장된 빌드 도구와 의존성을 사용했습니다.

| 항목 | 확인 결과 |
|---|---|
| 백업 감시 | 서버·PC·경로 테스트 30건이 통과했습니다. 의존 파일 13개 모두 Git에 저장된 바이트와 복제본이 같고 지정된 해시와 일치했습니다. |
| 호스트와 검증 도구 | 호스트 설정 검사 30건, 운영 도구 모의 테스트 6건, 판매 조회 모의 테스트 9건과 별도 음원 요청 제어 검사가 통과했습니다. |
| 관리자 메일 | Java 클래스 3개를 컴파일하고 관련 스크립트 구문을 검사했습니다. 발송과 수신은 시험하지 않았습니다. |
| 애플리케이션 | B2 전용 표식은 B2 JAR에만 있었고 두 JAR 모두 일회성 음원 작업 코드를 포함하지 않았습니다. Java 테스트 코드는 컴파일까지 확인했습니다. MA가 수행한 프런트엔드 빌드도 성공했습니다. |

검증한 임시 트리는 `999357fe`입니다. 이후 문서를 포함한 최종 게시본과의 대조는 별도 절차입니다. 운영 서버·DB·백업 예약·가오픈 범위·원본 다운로드 제한은 변경하지 않았습니다. 실제 백업 성공과 복원 여부는 이번 검사로 확인할 수 없습니다.

[승인 범위](REQ-20261223-ATS-004.md) · [재현 명령과 해시, 임시 Git 설정 및 콘솔 오류 처리 기록](../agent/WI-20261223-ATS-036-evidence-pack.md)
