# ch01 / L1_intro — OpenCV 기초 원리

> 상위 허브: [ch01_basics_and_viewer](../README.md) · 저장소 루트: [learn_opencv](../../../README.md)

각 `.py` 스크립트는 Jupytext `# %%` 셀 구조로 작성되어 있어 터미널 CLI 실행과 Jupyter 노트북(`.ipynb`) 셀 실행을 모두 지원합니다.

```mermaid
flowchart LR
    S1["L1_01 imread & shape"] --> S2["L1_02 BGR/RGB/Gray"]
    S2 --> S3["L1_03 Head imshow"]
    S3 --> S4["L1_04 Headless Agg"]
    S4 --> S5["L1_05 도형 & 한글"]
```

## 실습 파일 목록

| 번호 | Python 스크립트 | Jupyter 노트북 | 핵심 개념 |
| :---: | :--- | :--- | :--- |
| 01 | [L1_01_imread_shape_dtype.py](./L1_01_imread_shape_dtype.py) | [L1_01_imread_shape_dtype.ipynb](./L1_01_imread_shape_dtype.ipynb) | `cv2.imread` 플래그별 `shape(H,W,C)`, `dtype`, `nbytes` |
| 02 | [L1_02_bgr_rgb_gray_slicing.py](./L1_02_bgr_rgb_gray_slicing.py) | [L1_02_bgr_rgb_gray_slicing.ipynb](./L1_02_bgr_rgb_gray_slicing.ipynb) | `BGR`↔`RGB`, `Grayscale`, 채널 분리·병합 |
| 03 | [L1_03_imshow_head_window.py](./L1_03_imshow_head_window.py) | [L1_03_imshow_head_window.ipynb](./L1_03_imshow_head_window.ipynb) | `has_gui_display()` 가드 기반 Head 윈도우 제어 |
| 04 | [L1_04_headless_imwrite_matplotlib.py](./L1_04_headless_imwrite_matplotlib.py) | [L1_04_headless_imwrite_matplotlib.ipynb](./L1_04_headless_imwrite_matplotlib.ipynb) | Headless `cv2.imwrite` + Matplotlib `Agg` 저장 |
| 05 | [L1_05_draw_shapes_korean_text.py](./L1_05_draw_shapes_korean_text.py) | [L1_05_draw_shapes_korean_text.ipynb](./L1_05_draw_shapes_korean_text.ipynb) | 도형 드로잉 + Pillow 한글 텍스트 오버레이 |

## 실행 예시

```bash
python chapters/ch01_basics_and_viewer/L1_intro/L1_01_imread_shape_dtype.py --view-mode headless
python chapters/ch01_basics_and_viewer/L1_intro/L1_05_draw_shapes_korean_text.py --view-mode auto
```
