# ch01 / L2_practice — 환경 진단 & 배치 이미지 감사

> 상위 허브: [ch01_basics_and_viewer](../README.md) · 저장소 루트: [learn_opencv](../../../README.md)

`L1`에서 익힌 배열·색공간·통합 뷰어 원리를 묶어, 실행 환경 충돌을 진단하고 배치 이미지의 해상도·채널·무결성을 리포트로 검증합니다.

```mermaid
flowchart LR
    A["환경 점검 (L2_01)"] --> B["conflict / GUI 확인"]
    B --> C["배치 스캔 (L2_02)"]
    C --> D["JSON / Markdown 리포트"]
```

## 실습 파일 목록

| 번호 | 스크립트 | 주요 출력 | 핵심 기능 |
| :---: | :--- | :--- | :--- |
| 01 | [L2_01_env_and_viewer_diag.py](./L2_01_env_and_viewer_diag.py) | `outputs/ch01/L2_01_env_diag.json`, `.png` | `diagnose_opencv_env()` 진단 + 뷰 모드 시연 |
| 02 | [L2_02_batch_image_audit.py](./L2_02_batch_image_audit.py) | `outputs/ch01/L2_02_batch_audit.{json,md}` | `batch_parts/` + `samples/*.png` 무결성 감사 |

## 실행 예시

```bash
python chapters/ch01_basics_and_viewer/L2_practice/L2_01_env_and_viewer_diag.py --view-mode headless
python chapters/ch01_basics_and_viewer/L2_practice/L2_02_batch_image_audit.py --view-mode headless
```
