> 상위 허브: [ch06_video_and_streaming](../README.md)

# Chapter 06 · L1_intro: 비디오 기초 실습

Jupytext `# %%` 셀 기반으로 작성된 4개의 기초 실습을 통해 `VideoCapture`/`VideoWriter` 컨텍스트 관리, 키프레임 샘플링, MOG2 배경 차분, Head/Headless 통합 루프를 익힙니다.

> **왜 `L1_intro` 단계가 필요한가**: 단일 스레드 I/O·코덱·배경 차분 원리를 이해하지 못하면 멀티스레드 큐나 웹 스트리밍에서 리소스 누수·프레임 깨짐이 발생합니다. 실시간 병목·원격 관제는 **`L2_practice`**에서 해결합니다.

```mermaid
flowchart LR
    A["L1_01 코덱·메타"] --> B["L1_02 키프레임 샘플링"]
    B --> C["L1_03 MOG2 배경 차분"]
    C --> D["L1_04 Head/Headless 루프"]
```

## 실습 목록

| 번호 | 스크립트 (`.py`) | 노트북 (`.ipynb`) | 사용 이유 & 핵심 내용 (한계·보완) |
| :--- | :--- | :--- | :--- |
| **L1-01** | [L1_01_video_read_write_codec.py](./L1_01_video_read_write_codec.py) | [L1_01_video_read_write_codec.ipynb](./L1_01_video_read_write_codec.ipynb) | 해상도·FPS·FourCC 불일치 방지용 메타 조회·안전 복사 (OS별 코덱 지원 차이 주의) |
| **L1-02** | [L1_02_fps_keyframe_sampling.py](./L1_02_fps_keyframe_sampling.py) | [L1_02_fps_keyframe_sampling.ipynb](./L1_02_fps_keyframe_sampling.ipynb) | 중복 프레임 연산 절감용 일정 간격 키프레임 추출 (고속 이벤트 누락 가능) |
| **L1-03** | [L1_03_bg_subtraction_mog2.py](./L1_03_bg_subtraction_mog2.py) | [L1_03_bg_subtraction_mog2.ipynb](./L1_03_bg_subtraction_mog2.ipynb) | 정적 `absdiff` 조명 한계 극복용 MOG2 전경 분할 (카메라 흔들림·그림자 오탐 주의) |
| **L1-04** | [L1_04_video_head_vs_headless_loop.py](./L1_04_video_head_vs_headless_loop.py) | [L1_04_video_head_vs_headless_loop.ipynb](./L1_04_video_head_vs_headless_loop.ipynb) | 서버 크래시 없는 GUI/Headless 통합 비디오 루프 (단일 스레드 처리 지연 누적) |
