# OpenCV 컴퓨터 비전 전처리 & 영상 스트림 실무 (`learn_opencv`)

> **AI 엔지니어·컴퓨터 비전 실무 입문자 대상 실습 저장소 & 교안 · GitHub Pages 웹 PPT**  
> 픽셀·색공간·Head/Headless 이중 뷰어 → 기하·원근·ROI → 명암·히스토그램·HSV 마스킹 → 필터링·이진화 → 엣지·모폴로지·컨투어 결함 탐지 → 멀티스레드 비디오·MJPEG 스트리밍 → PyTorch 텐서·Letterbox·AlbumentationsX BBox 증강까지 **단일 저장소 완주 구조**로 구성했습니다.

- **웹 PPT (GitHub Pages)**: [홈 포털](https://yojulab.github.io/learn_opencv/) · [프롤로그 (4장)](https://yojulab.github.io/learn_opencv/prologue.html) · [메인 강의 (36장)](https://yojulab.github.io/learn_opencv/lecture.html) · [발표자 창](https://yojulab.github.io/learn_opencv/presenter.html)
- **도메인 컨텍스트**: 제조·설비 외관 부품 검사(저조도·역광 부품, 기울어진 계기판, 노이즈 혼합 부품, 정상/결함 차영상), 컨베이어 영상 스트림, 객체 검출 데이터셋(COCO/YOLO) 전처리
- **주요 기술 스택**: OpenCV (`head`/`headless`) · NumPy · Pillow · Matplotlib · AlbumentationsX (`pip install albumentationsx`, `import albumentations as A`) · FastAPI(MJPEG) · PyTorch 호환 텐서 · Docker Compose
- **이전 저장소 자산**: 기존 스크립트, 레거시 챕터 및 보조 데이터는 [`etc/README.md`](./etc/README.md)에 안전하게 아카이브했습니다.

---

## 1. 전체 학습 아키텍처

```mermaid
flowchart LR
    C1["Ch.1 픽셀·색공간·뷰어"] --> C2["Ch.2 기하·원근·ROI"]
    C2 --> C3["Ch.3 명암·히스토그램·HSV"]
    C3 --> C4["Ch.4 필터링·이진화"]
    C4 --> C5["Ch.5 엣지·모폴로지·컨투어"]
    C5 --> C6["Ch.6 비디오·스트리밍"]
    C6 --> C7["Ch.7 딥러닝 전처리·증강"]
```

```mermaid
flowchart TD
    L1["L1_intro: .py + .ipynb (Colab·로컬 단계별 입문)"] --> L2["L2_practice: .py 전용 (shared 모듈화·실전 파이프라인)"]
    L2 --> L3["L3_advanced: .py 전용 (Ch.06~07 CLI·이벤트 레코더 확장)"]
```

---

## 2. 표준 디렉터리 구조 및 허브 문서

| 경로 | 허브 안내 | 역할 |
| :--- | :--- | :--- |
| `chapters/` | [chapters/README.md](./chapters/README.md) | `ch01`~`ch07` 및 하위 `L1_intro`/`L2_practice`/`L3_advanced` 전체 코드 |
| `docs/` | [docs/README.md](./docs/README.md) | `ch01`~`ch07` 교안, Pure-SVG 웹 PPT(`index.html`/`lecture.html`/`prologue.html`), 시각화 대시보드(`viz/`) |
| `shared/` | [shared/README.md](./shared/README.md) | 공통 경로·시드(`config.py`), Head/Headless 뷰어(`viewer.py`), 그리드·한글 폰트(`grid_utils.py`), 비디오 I/O(`video_io.py`) |
| `data/` | [data/README.md](./data/README.md) | 합성 샘플 생성기(`generate_synthetic_assets.py`) 및 `data/samples/` 산출물 안내 |
| `dockers/` | [dockers/README.md](./dockers/README.md) | `app` / `head` (GUI·X11) / `headless` (CI·MJPEG) 분리 Docker Compose |
| `etc/` | [etc/README.md](./etc/README.md) | 레거시 스크립트, 이전 챕터 및 주제 외 자료 아카이브 |
| `tests/` | `tests/test_dod.py` | Ruff/노트북 1:1/README 다이어그램/내부 링크/스모크 DoD 검증 |

---

## 3. 챕터별 교안 및 실습 코드 맵

| 챕터 | 챕터 안내 (`README.md`) | 교안 (`docs/`) | `L1_intro/` (`.py`+`.ipynb`) | `L2_practice/` (`.py`) | `L3_advanced/` (`.py`) |
| :---: | :--- | :--- | :---: | :---: | :---: |
| **Ch.1** | [ch01_basics_and_viewer](./chapters/ch01_basics_and_viewer/README.md) | [교안](./docs/ch01_basics_and_viewer.md) | [5쌍](./chapters/ch01_basics_and_viewer/L1_intro/README.md) | [2개](./chapters/ch01_basics_and_viewer/L2_practice/README.md) | - |
| **Ch.2** | [ch02_geometry_and_roi](./chapters/ch02_geometry_and_roi/README.md) | [교안](./docs/ch02_geometry_and_roi.md) | [5쌍](./chapters/ch02_geometry_and_roi/L1_intro/README.md) | [2개](./chapters/ch02_geometry_and_roi/L2_practice/README.md) | - |
| **Ch.3** | [ch03_color_and_histogram](./chapters/ch03_color_and_histogram/README.md) | [교안](./docs/ch03_color_and_histogram.md) | [5쌍](./chapters/ch03_color_and_histogram/L1_intro/README.md) | [2개](./chapters/ch03_color_and_histogram/L2_practice/README.md) | - |
| **Ch.4** | [ch04_filter_and_threshold](./chapters/ch04_filter_and_threshold/README.md) | [교안](./docs/ch04_filter_and_threshold.md) | [5쌍](./chapters/ch04_filter_and_threshold/L1_intro/README.md) | [2개](./chapters/ch04_filter_and_threshold/L2_practice/README.md) | - |
| **Ch.5** | [ch05_edge_morph_contour](./chapters/ch05_edge_morph_contour/README.md) | [교안](./docs/ch05_edge_morph_contour.md) | [5쌍](./chapters/ch05_edge_morph_contour/L1_intro/README.md) | [2개](./chapters/ch05_edge_morph_contour/L2_practice/README.md) | - |
| **Ch.6** | [ch06_video_and_streaming](./chapters/ch06_video_and_streaming/README.md) | [교안](./docs/ch06_video_and_streaming.md) | [4쌍](./chapters/ch06_video_and_streaming/L1_intro/README.md) | [2개](./chapters/ch06_video_and_streaming/L2_practice/README.md) | [모션 이벤트 레코더](./chapters/ch06_video_and_streaming/L3_advanced/README.md) |
| **Ch.7** | [ch07_dl_prep_and_augmentation](./chapters/ch07_dl_prep_and_augmentation/README.md) | [교안](./docs/ch07_dl_prep_and_augmentation.md) | [5쌍](./chapters/ch07_dl_prep_and_augmentation/L1_intro/README.md) | [2개](./chapters/ch07_dl_prep_and_augmentation/L2_practice/README.md) | [비디오→데이터셋 CLI](./chapters/ch07_dl_prep_and_augmentation/L3_advanced/README.md) |

---

## 4. 설치 및 실행 가이드

### 의존성 설치 & 합성 샘플 생성
```bash
pip install -e ".[headless,dev]"
python data/generate_synthetic_assets.py
```

### Head (GUI 창) 환경 사용 시
```bash
# opencv-python과 opencv-python-headless 혼재 설치를 피하고 한 가지 패키지 세트만 설치하세요.
pip uninstall -y opencv-python-headless
pip install -e ".[head,dev]"
```

### Jupytext 변환 및 자동 검증 (DoD)
```bash
ruff check .
jupytext --to ipynb chapters/ch*/L1_intro/*.py
python -m compileall -q shared chapters data
pytest -v
```
