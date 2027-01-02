# ch01 / L2_practice — 환경 진단 & 배치 이미지 감사

> 상위 허브: [ch01_basics_and_viewer](../README.md) · 저장소 루트: [learn_opencv](../../../README.md)

`L1`에서 익힌 배열·색공간·통합 뷰어 원리를 묶어, 실행 환경 충돌을 진단하고 배치 이미지의 해상도·채널·무결성을 리포트로 검증합니다.

> **왜 `L2_practice` 단계가 필요한가**: `L1`의 개별 스크립트만으로는 CI/현장 배포 시 패키지 혼재 충돌과 대량 손상 파일 유입을 일괄 차단하기 어렵습니다. JSON/Markdown 리포트 기반 자동화로 해결하되, 내용물의 기하·조명 불량 판정은 **Ch.02~03**에서 보완합니다.

```mermaid
flowchart LR
    A["환경 점검 (L2_01)"] --> B["conflict / GUI 확인"]
    B --> C["배치 스캔 (L2_02)"]
    C --> D["JSON / Markdown 리포트"]
```

## 실습 파일 목록

| 번호 | 스크립트 | 주요 출력 | 사용 이유 & 핵심 기능 (한계·보완) |
| :---: | :--- | :--- | :--- |
| 01 | [L2_01_env_and_viewer_diag.py](./L2_01_env_and_viewer_diag.py) | `outputs/ch01/L2_01_env_diag.json`, `.png` | `head`/`headless` 혼재 충돌 사전 진단 및 뷰 모드 분기 검증 (자동 패키지 제거는 미수행) |
| 02 | [L2_02_batch_image_audit.py](./L2_02_batch_image_audit.py) | `outputs/ch01/L2_02_batch_audit.{json,md}` | `batch_parts/`·`samples/` 손상·채널 불일치 자동 감사 (블러·노이즈 등 화질 저하는 미검사) |

## 실행 예시

```bash
python chapters/ch01_basics_and_viewer/L2_practice/L2_01_env_and_viewer_diag.py --view-mode headless
python chapters/ch01_basics_and_viewer/L2_practice/L2_02_batch_image_audit.py --view-mode headless
```
