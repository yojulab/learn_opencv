# ch01 / L1_intro — OpenCV 기초 원리

> 상위 허브: [ch01_basics_and_viewer](../README.md) · 저장소 루트: [learn_opencv](../../../README.md)

각 `.py` 스크립트는 Jupytext `# %%` 셀 구조로 작성되어 있어 터미널 CLI 실행과 Jupyter 노트북(`.ipynb`) 셀 실행을 모두 지원합니다.

> **왜 `L1_intro` 단계가 필요한가**: 환경 진단·배치 감사를 곧바로 실행하면 `BGR` 색 반전이나 `namedWindowImpl` 크래시 원인을 분리하기 어렵습니다. 셀 단위로 배열·색공간·뷰어 원리를 먼저 검증하되, 단일 샘플 위주 한계는 **`L2_practice`**에서 모듈화·배치화로 해결합니다.

```mermaid
flowchart LR
    S1["L1_01 imread & shape"] --> S2["L1_02 BGR/RGB/Gray"]
    S2 --> S3["L1_03 Head imshow"]
    S3 --> S4["L1_04 Headless Agg"]
    S4 --> S5["L1_05 도형 & 한글"]
```

## 실습 파일 목록

| 번호 | Python 스크립트 | Jupyter 노트북 | 사용 이유 & 핵심 개념 (한계·보완) |
| :---: | :--- | :--- | :--- |
| 01 | [L1_01_imread_shape_dtype.py](./L1_01_imread_shape_dtype.py) | [L1_01_imread_shape_dtype.ipynb](./L1_01_imread_shape_dtype.ipynb) | 메모리·채널 누락 사전 확인을 위한 `shape(H,W,C)`·`dtype`·`nbytes` 점검 (잘못된 경로 `None` 반환 주의) |
| 02 | [L1_02_bgr_rgb_gray_slicing.py](./L1_02_bgr_rgb_gray_slicing.py) | [L1_02_bgr_rgb_gray_slicing.ipynb](./L1_02_bgr_rgb_gray_slicing.ipynb) | Matplotlib·DL 연동 시 색 반전 방지용 `BGR↔RGB`·`Grayscale` 변환 (1/3채널 불일치 주의) |
| 03 | [L1_03_imshow_head_window.py](./L1_03_imshow_head_window.py) | [L1_03_imshow_head_window.ipynb](./L1_03_imshow_head_window.ipynb) | 로컬 디버깅 창 표시를 `has_gui_display()`로 보호해 무인 서버 크래시 방지 (Headless에선 파일 저장 분기) |
| 04 | [L1_04_headless_imwrite_matplotlib.py](./L1_04_headless_imwrite_matplotlib.py) | [L1_04_headless_imwrite_matplotlib.ipynb](./L1_04_headless_imwrite_matplotlib.ipynb) | Docker/CI 무인 환경 결과 기록용 `imwrite` + Matplotlib `Agg` 저장 (실시간 인터랙션 불가) |
| 05 | [L1_05_draw_shapes_korean_text.py](./L1_05_draw_shapes_korean_text.py) | [L1_05_draw_shapes_korean_text.ipynb](./L1_05_draw_shapes_korean_text.ipynb) | `cv2.putText` 한글 `???` 깨짐 해결을 위한 Pillow TrueType 오버레이 (OS별 폰트 경로 차이 주의) |

## 실행 예시

```bash
python chapters/ch01_basics_and_viewer/L1_intro/L1_01_imread_shape_dtype.py --view-mode headless
python chapters/ch01_basics_and_viewer/L1_intro/L1_05_draw_shapes_korean_text.py --view-mode auto
```
