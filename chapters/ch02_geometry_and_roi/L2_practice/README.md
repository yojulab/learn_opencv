# ch02 / L2_practice — 투시 보정기 & 멀티 ROI 일괄 크로퍼

> 상위 허브: [ch02_geometry_and_roi](../README.md) · 저장소 루트: [learn_opencv](../../../README.md)

실제 좌표 메타데이터(`panel_corners.json`, `roi_templates.json`)를 읽어 재현 가능한 Headless 기하 전처리 파이프라인을 실행합니다.

```mermaid
flowchart LR
    A["tilted_panel.png + corners.json"] --> B["L2_01 정면 보정"]
    C["roi_templates.json"] --> D["L2_02 멀티 ROI 크롭"]
    B --> E["outputs/ch02/"]
    D --> E
```

## 실습 파일 목록

| 번호 | 스크립트 | 주요 출력 | 핵심 기능 |
| :---: | :--- | :--- | :--- |
| 01 | [L2_01_panel_perspective_rectifier.py](./L2_01_panel_perspective_rectifier.py) | `outputs/ch02/L2_01_rectified_*.png` | 기울어진 계기판 정면 보정 + 전/후 비교 패널 |
| 02 | [L2_02_batch_roi_cropper.py](./L2_02_batch_roi_cropper.py) | `outputs/ch02/rois/*.png`, 컨택트 시트 | `roi_templates.json` 멀티 ROI 일괄 크롭 + 2x2 시트 |

## 실행 예시

```bash
python chapters/ch02_geometry_and_roi/L2_practice/L2_01_panel_perspective_rectifier.py --view-mode headless
python chapters/ch02_geometry_and_roi/L2_practice/L2_02_batch_roi_cropper.py --view-mode headless
```
