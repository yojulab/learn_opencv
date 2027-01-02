# Chapter 03 — L2 실무 실습 (`L2_practice`)

> 상위 허브: [Chapter 03 README](../README.md) | 저장소 루트: [learn_opencv README](../../../README.md)

저조도·역광 부품 영상(`lowlight_backlit_part.png`)의 대비를 왜곡 없이 복원하고, 조명 변화에 강건한 HSV 컬러 검사기를 CLI 기반으로 실행합니다.

## 실무 처리 흐름

```mermaid
flowchart LR
    IN["lowlight_backlit_part.png"] --> LAB["BGR -> LAB 분리"]
    LAB --> CLAHE["L채널 CLAHE 보정"]
    CLAHE --> INSPECT["HSV 4색 마커 검사"]
    INSPECT --> OUT["2x2 패널 + JSON 리포트"]
```

## 파일 목록

| 번호 | 스크립트 | 입력 자산 | 핵심 기능 | 주요 산출물 (`outputs/ch03/`) |
| :---: | :--- | :--- | :--- | :--- |
| 01 | [L2_01_lowlight_clahe_enhancer.py](./L2_01_lowlight_clahe_enhancer.py) | `lowlight_backlit_part.png` | LAB L채널 CLAHE 보정 + 전/후 히스토그램 및 통계 출력 | `l2_01_lowlight_clahe_panel.png`, `l2_01_metrics.json` |
| 02 | [L2_02_hsv_color_inspector.py](./L2_02_hsv_color_inspector.py) | `reference_clean_part.png` / `lowlight_backlit_part.png` | 다중 색상 HSV 검출(Red 2구간 래핑 포함) + 2x2 검사 패널 | `l2_02_hsv_inspector_grid.png`, `l2_02_report.json` |

## 실행 예시

```bash
python3 chapters/ch03_color_and_histogram/L2_practice/L2_01_lowlight_clahe_enhancer.py \
  --clip-limit 2.5 --tile-size 8 --view-mode headless

python3 chapters/ch03_color_and_histogram/L2_practice/L2_02_hsv_color_inspector.py \
  --source lowlight --view-mode headless
```
