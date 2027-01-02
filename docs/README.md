# `docs/` — 교안, GitHub Pages 순수 SVG 웹 PPT 및 시각화 대시보드

> 상위 허브: [README.md](../README.md) | 실습 코드: [chapters/README.md](../chapters/README.md)

`docs/` 디렉터리는 Markdown 교안과 GitHub Pages 배포용 **Pure-SVG 웹 PPT(프롤로그 4장 + 메인 강의 36장)**, 그리고 다크 테마 인라인 SVG 시각화 대시보드(`viz/`)를 함께 관리합니다.

## 1. 웹 PPT 구조

```mermaid
flowchart LR
    HOME["index.html (홈 포털)"] --> PRO["prologue.html (프롤로그 4장)"]
    HOME --> LEC["lecture.html (메인 강의 36장)"]
    LEC --> PRES["presenter.html (발표자 창)"]
    LEC --> VIZ["viz/ch01~ch07.html (시각화)"]
```

## 2. 핵심 파일 및 페이지 안내

| 경로 | 역할 | 설명 |
| :--- | :--- | :--- |
| `index.html` | 웹 PPT 홈 포털 | 파트별 빠른 진입 카드 5종 + 7챕터 반응형 학습 지도 테이블 |
| `prologue.html` | 프롤로그 (4장) | 강사 소개, 원본 불량·환경 충돌 사고 사례, 4대 안전 원칙, 합성 샘플 구조 |
| `lecture.html` | 메인 강의 (36장) | Opening(3) → Part 1(9) → Part 2(13) → Part 3(9) → Closing(2) |
| `presenter.html` | 발표자 창 | `BroadcastChannel('opencv-ppt-sync')` 실시간 슬라이드·메모·경과 시간 동기화 |
| `deck.css` / `engine.js` / `ui.js` | 공통 엔진·UI | 1920×1080 스테이지 스케일링, 키보드 내비게이션, 순수 SVG 빌더 |
| `slides/*.js` | 슬라이드 정의 | `00_manifest.js`, `p_prologue.js`, `s0_opening.js` ~ `s4_closing.js` |

## 3. 챕터별 교안 & 시각화 대시보드 매핑

| 챕터 | 교안 (`.md`) | 시각화 대시보드 (`viz/`) | 메인 슬라이드 해시 |
| :---: | :--- | :--- | :--- |
| **Ch.01** | [ch01_basics_and_viewer.md](./ch01_basics_and_viewer.md) | [ch01_basics_and_viewer.html](./viz/ch01_basics_and_viewer.html) | `lecture.html#ch01-concept` |
| **Ch.02** | [ch02_geometry_and_roi.md](./ch02_geometry_and_roi.md) | [ch02_geometry_and_roi.html](./viz/ch02_geometry_and_roi.html) | `lecture.html#ch02-concept` |
| **Ch.03** | [ch03_color_and_histogram.md](./ch03_color_and_histogram.md) | [ch03_color_and_histogram.html](./viz/ch03_color_and_histogram.html) | `lecture.html#ch03-concept` |
| **Ch.04** | [ch04_filter_and_threshold.md](./ch04_filter_and_threshold.md) | [ch04_filter_and_threshold.html](./viz/ch04_filter_and_threshold.html) | `lecture.html#ch04-concept` |
| **Ch.05** | [ch05_edge_morph_contour.md](./ch05_edge_morph_contour.md) | [ch05_edge_morph_contour.html](./viz/ch05_edge_morph_contour.html) | `lecture.html#ch05-concept` |
| **Ch.06** | [ch06_video_and_streaming.md](./ch06_video_and_streaming.md) | [ch06_video_and_streaming.html](./viz/ch06_video_and_streaming.html) | `lecture.html#ch06-concept` |
| **Ch.07** | [ch07_dl_prep_and_augmentation.md](./ch07_dl_prep_and_augmentation.md) | [ch07_dl_prep_and_augmentation.html](./viz/ch07_dl_prep_and_augmentation.html) | `lecture.html#ch07-concept` |

## 4. 왜 교안 · 웹 PPT · `viz/`를 함께 분리 운영하는가

- **해결하는 문제**: 텍스트 교안(`.md`)만으로는 채널 반전·호모그래피·필터 커널·Letterbox 좌표 변화를 직관적으로 이해하기 어렵고, 외부 CDN 의존 시각화는 오프라인·GitHub Pages 배포 시 깨질 위험이 있습니다.
- **본 구조의 해결점**: Markdown 교안(재현 코드·트러블슈팅), 순수 SVG 기반 웹 PPT(강의·발표자 동기화), 챕터별 독립 다크 테마 대시보드(`viz/`)를 분리해 오프라인 안정성과 가독성을 동시에 확보합니다.
- **한계 및 주의점**: 정적 SVG 다이어그램은 실제 카메라 영상의 실시간 파라미터 튜닝을 대체하지 못하므로, `chapters/` 실습 스크립트 실행 결과(`outputs/`)와 반드시 교차 확인해야 합니다.

## 5. 키보드 단축키

- `→` / `Space` / `Enter`: 다음 슬라이드
- `←` / `Backspace`: 이전 슬라이드
- `O`: 전체 목차 열기 · `P`: 발표자 창 열기 · `F`: 전체 화면 · `A`: 문제 정답 공개 토글
