# Chapter 03 — L2 실무 실습 (`L2_practice`)

> 상위 허브: [Chapter 03 README](../README.md) | 저장소 루트: [learn_opencv README](../../../README.md)

저조도·역광 부품 영상(`lowlight_backlit_part.png`)의 대비를 왜곡 없이 복원하고, 조명 변화에 강건한 HSV 컬러 검사기를 CLI 기반으로 실행합니다.

> **왜 `L2_practice` 단계가 필요한가**: `L1`의 단순 API 호출만으로는 `clipLimit`/`tileGridSize` 튜닝과 다중 색상 정량 리포트를 반복 검증하기 어렵습니다. CLI·JSON 자동화로 해결하되, 암부 노이즈·그림자는 **Ch.04 필터·적응형 이진화**로 보완합니다.

## 실무 처리 흐름

```mermaid
flowchart LR
    IN["lowlight_backlit_part.png"] --> LAB["BGR -> LAB 분리"]
    LAB --> CLAHE["L채널 CLAHE 보정"]
    CLAHE --> INSPECT["HSV 4색 마커 검사"]
    INSPECT --> OUT["2x2 패널 + JSON 리포트"]
```

## 파일 목록

| 번호 | 스크립트 | 입력 자산 | 사용 이유 & 핵심 기능 (한계·보완) | 주요 산출물 (`outputs/ch03/`) |
| :---: | :--- | :--- | :--- | :--- |
| 01 | [L2_01_lowlight_clahe_enhancer.py](./L2_01_lowlight_clahe_enhancer.py) | `lowlight_backlit_part.png` | 색 왜곡 없이 역광·암부 디테일 복원 (과도한 `clipLimit` 시 노이즈 증폭) | `l2_01_lowlight_clahe_panel.png`, `l2_01_metrics.json` |
| 02 | [L2_02_hsv_color_inspector.py](./L2_02_hsv_color_inspector.py) | `reference_clean_part.png` / `lowlight_backlit_part.png` | 저조도 컬러 마커 유무·면적 판정 (강한 반사·무채색 오탐 주의) | `l2_02_hsv_inspector_grid.png`, `l2_02_report.json` |

## 실행 예시

```bash
python3 chapters/ch03_color_and_histogram/L2_practice/L2_01_lowlight_clahe_enhancer.py \
  --clip-limit 2.5 --tile-size 8 --view-mode headless

python3 chapters/ch03_color_and_histogram/L2_practice/L2_02_hsv_color_inspector.py \
  --source lowlight --view-mode headless
```
