# ch02 / L1_intro — 기하 변환 & ROI 원리

> 상위 허브: [ch02_geometry_and_roi](../README.md) · 저장소 루트: [learn_opencv](../../../README.md)

각 `.py` 스크립트는 Jupytext `# %%` 셀 구조로 CLI 실행과 Jupyter 노트북(`.ipynb`) 실행을 모두 지원합니다.

> **왜 `L1_intro` 단계가 필요한가**: 실전 투시 보정기에 바로 들어가면 보간법 오사용·꼭짓점 꼬임·`selectROI` 블로킹 원인을 구분하기 어렵습니다. 변환 자유도와 좌표계를 먼저 직관화하고, JSON 재현 배치는 **`L2_practice`**에서 확장합니다.

```mermaid
flowchart LR
    S1["L1_01 보간법"] --> S2["L1_02 크롭/회전"]
    S2 --> S3["L1_03 아핀"]
    S3 --> S4["L1_04 투시"]
    S4 --> S5["L1_05 ROI 선택"]
```

## 실습 파일 목록

| 번호 | Python 스크립트 | Jupyter 노트북 | 사용 이유 & 핵심 개념 (한계·보완) |
| :---: | :--- | :--- | :--- |
| 01 | [L1_01_resize_interpolations.py](./L1_01_resize_interpolations.py) | [L1_01_resize_interpolations.ipynb](./L1_01_resize_interpolations.ipynb) | 축소 에일리어싱·확대 흐림 방지용 `AREA`/`LINEAR`/`CUBIC` 비교 (비율 무시 시 객체 왜곡) |
| 02 | [L1_02_crop_flip_rotate.py](./L1_02_crop_flip_rotate.py) | [L1_02_crop_flip_rotate.ipynb](./L1_02_crop_flip_rotate.ipynb) | 검사 영역 집중 및 각도 정렬용 슬라이싱·반전·회전 행렬 (모서리 잘림 클리핑 주의) |
| 03 | [L1_03_affine_transform.py](./L1_03_affine_transform.py) | [L1_03_affine_transform.ipynb](./L1_03_affine_transform.ipynb) | 평행성 유지 기울기 보정용 3점 아핀 변환 (원근 사다리꼴 왜곡은 미해결) |
| 04 | [L1_04_perspective_homography.py](./L1_04_perspective_homography.py) | [L1_04_perspective_homography.ipynb](./L1_04_perspective_homography.ipynb) | 사다리꼴 계기판·문서 정면화용 4점 투시 변환 (점 순서 오류 시 꼬임, 곡면 불가) |
| 05 | [L1_05_roi_mouse_vs_config.py](./L1_05_roi_mouse_vs_config.py) | [L1_05_roi_mouse_vs_config.ipynb](./L1_05_roi_mouse_vs_config.ipynb) | GUI 마우스 선택의 무인 환경 멈춤을 JSON 템플릿 분기로 해결 (고정 좌표 의존) |

## 실행 예시

```bash
python chapters/ch02_geometry_and_roi/L1_intro/L1_01_resize_interpolations.py --view-mode headless
python chapters/ch02_geometry_and_roi/L1_intro/L1_04_perspective_homography.py --view-mode headless
```
