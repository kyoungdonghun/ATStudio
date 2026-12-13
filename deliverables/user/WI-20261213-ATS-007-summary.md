# WI-20261213-ATS-007 합성 백업·복구 자료

2026-12-13 KST에 Windows에서 [합성 ZIP](../../build/WI-20261213-ATS-007/synthetic.zip)을 만들었다. B2 시험 JAR, 합성 SQL, 공개 미디어 5개, 합성 비공개 첨부 1개, WI047/03 작업기 ZIP으로 구성했다.

- restic으로 9개 파일을 복원한 뒤 새 일회용 MySQL에 SQL을 넣었다. 52개 테이블과 8행이 원본과 일치했다. 공개 미디어 5개가 디코딩됐다.
- 로컬 검사 12건이 통과했고, 별도 Windows restic 재시험도 9개 파일이 일치했다.
- Linux용 검사기는 파일 복원만 수행한다. 실제 VPS에서 실행하지 않았다. Linux DB 복구·Java 기동·백업 작업 실행·B1 연속성·정리는 확인되지 않았다.

[검증 근거와 파일 해시](../agent/WI-20261213-ATS-007-evidence-pack.md) · [실행 범위](../../scripts/deployment/backup/b2_field_payload/README.md)
