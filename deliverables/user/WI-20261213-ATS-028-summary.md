---
version: 1.0
last_updated: 2026-12-13
project: ATS
owner: se
category: work-summary
status: stable
dependencies:
  - path: ../agent/WI-20261213-ATS-028-evidence-pack.md
    reason: Local test results
---

# WI-028 재구독 시 재생목록 중복 생성 수정

활성 재생목록이 없을 때만 기본 목록을 만듭니다. 만료 후 같은 계정으로 구독했을 때 기존 목록이 3개면 3개, 10개면 10개로 유지됐습니다. 이름을 바꾼 목록과 저장한 곡 연결도 보존됐습니다.

12월 13일 로컬 B2 모의 결제 8건과 관련 회귀 시험 50건을 통과했습니다. 회귀 시험 첫 실행에서 1건이 테스트 데이터 생성 중 실패했습니다. 기존 후보에서도 같은 실패를 확인한 뒤 데이터 생성 시점만 고쳤고 원래 검증 조건을 모두 통과했습니다.

수정본은 별도 JAR에 보관했습니다. 기존 후보와 내용이 달라진 파일은 재생목록 서비스 한 개입니다. 운영 서버와 실제 결제는 시험하지 않았고 기존 초과 목록을 삭제하거나 변경하지 않았습니다. [검증 기록](../agent/WI-20261213-ATS-028-evidence-pack.md)
