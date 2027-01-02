# `chapters/` — 챕터별 실습 코드 허브 (`learn_opencv`)

> 상위 허브: [README.md](../README.md) | 교안·웹 PPT: [docs/README.md](../docs/README.md) | 공통 모듈: [shared/README.md](../shared/README.md)

`chapters/` 디렉터리는 OpenCV 컴퓨터 비전 전처리부터 영상 스트리밍·딥러닝 데이터셋 증강까지 **3개 Part, 7개 챕터**로 구성되며, 각 챕터는 `L1_intro`(기초 `.py` + `.ipynb`), `L2_practice`(실무 파이프라인 `.py`), 그리고 Ch.06~07의 `L3_advanced`(확장 CLI·이벤트 레코더 `.py`)로 단계화되어 있습니다.

## 1. 챕터 진행 흐름

```mermaid
flowchart LR
    P1["Part 1: 기초·기하 (Ch.01~02)"] --> P2["Part 2: 색·필터·특징 (Ch.03~05)"]
    P2 --> P3["Part 3: 비디오·DL 증강 (Ch.06~07)"]
```

## 2. 챕터별 폴더 및 레벨 구성

| Part | 챕터 | 폴더 안내 (`README.md`) | `L1_intro` | `L2_practice` | `L3_advanced` |
| :---: | :---: | :--- | :---: | :---: | :---: |
| **Part 1** | **Ch.01** | [ch01_basics_and_viewer](./ch01_basics_and_viewer/README.md) | [5쌍](./ch01_basics_and_viewer/L1_intro/README.md) | [2개](./ch01_basics_and_viewer/L2_practice/README.md) | - |
| **Part 1** | **Ch.02** | [ch02_geometry_and_roi](./ch02_geometry_and_roi/README.md) | [5쌍](./ch02_geometry_and_roi/L1_intro/README.md) | [2개](./ch02_geometry_and_roi/L2_practice/README.md) | - |
| **Part 2** | **Ch.03** | [ch03_color_and_histogram](./ch03_color_and_histogram/README.md) | [5쌍](./ch03_color_and_histogram/L1_intro/README.md) | [2개](./ch03_color_and_histogram/L2_practice/README.md) | - |
| **Part 2** | **Ch.04** | [ch04_filter_and_threshold](./ch04_filter_and_threshold/README.md) | [5쌍](./ch04_filter_and_threshold/L1_intro/README.md) | [2개](./ch04_filter_and_threshold/L2_practice/README.md) | - |
| **Part 2** | **Ch.05** | [ch05_edge_morph_contour](./ch05_edge_morph_contour/README.md) | [5쌍](./ch05_edge_morph_contour/L1_intro/README.md) | [2개](./ch05_edge_morph_contour/L2_practice/README.md) | - |
| **Part 3** | **Ch.06** | [ch06_video_and_streaming](./ch06_video_and_streaming/README.md) | [4쌍](./ch06_video_and_streaming/L1_intro/README.md) | [2개](./ch06_video_and_streaming/L2_practice/README.md) | [1개](./ch06_video_and_streaming/L3_advanced/README.md) |
| **Part 3** | **Ch.07** | [ch07_dl_prep_and_augmentation](./ch07_dl_prep_and_augmentation/README.md) | [5쌍](./ch07_dl_prep_and_augmentation/L1_intro/README.md) | [2개](./ch07_dl_prep_and_augmentation/L2_practice/README.md) | [1개](./ch07_dl_prep_and_augmentation/L3_advanced/README.md) |

## 3. 실행 공통 원칙

- `VIEW_MODE=auto|head|headless` 환경 변수로 GUI 창 표시와 파일 저장 모드를 자동 전환합니다.
- 모든 스크립트는 저장소 루트에서 `python chapters/<ch>/<level>/<file>.py` 형태로 실행하며, 산출물은 `outputs/` 하위에 저장됩니다.
- 노트북은 `jupytext --to ipynb chapters/ch*/L1_intro/*.py` 명령으로 1:1 생성·동기화합니다.
