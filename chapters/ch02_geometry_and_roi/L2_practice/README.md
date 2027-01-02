# ch02 / L2_practice — 투시 보정기 & 멀티 ROI 일괄 크로퍼

> 상위 허브: [ch02_geometry_and_roi](../README.md) · 저장소 루트: [learn_opencv](../../../README.md)

실제 좌표 메타데이터(`panel_corners.json`, `roi_templates.json`)를 읽어 재현 가능한 Headless 기하 전처리 파이프라인을 실행합니다.

> **왜 `L2_practice` 단계가 필요한가**: `L1`의 하드코딩 좌표 예제만으로는 설비별 다영역 검사·재현 자동화에 쓰기 어렵습니다. 외부 JSON 설정 기반 일괄 보정·크롭으로 해결하되, 자동 꼭짓점 검출·조명 보정은 **Ch.03/05**로 이어집니다.

```mermaid
flowchart LR
    A["tilted_panel.png + corners.json"] --> B["L2_01 정면 보정"]
    C["roi_templates.json"] --> D["L2_02 멀티 ROI 크롭"]
    B --> E["outputs/ch02/"]
    D --> E
```

## 실습 파일 목록

| 번호 | 스크립트 | 주요 출력 | 사용 이유 & 핵심 기능 (한계·보완) |
| :---: | :--- | :--- | :--- |
| 01 | [L2_01_panel_perspective_rectifier.py](./L2_01_panel_perspective_rectifier.py) | `outputs/ch02/L2_01_rectified_*.png` | OCR·게이지 판독 정확도 확보용 계기판 정면 보정·비교 패널 (사전 코너 좌표 필요) |
| 02 | [L2_02_batch_roi_cropper.py](./L2_02_batch_roi_cropper.py) | `outputs/ch02/rois/*.png`, 컨택트 시트 | 무인 라인 다영역 검사 구역 일괄 추출·시트 검수 (카메라 흔들림 시 위치 오차 발생) |

## 실행 예시

```bash
python chapters/ch02_geometry_and_roi/L2_practice/L2_01_panel_perspective_rectifier.py --view-mode headless
python chapters/ch02_geometry_and_roi/L2_practice/L2_02_batch_roi_cropper.py --view-mode headless
```
