> 상위 허브: [ch06_video_and_streaming](../README.md)

# Chapter 06 · L1_intro: 비디오 기초 실습

Jupytext `# %%` 셀 기반으로 작성된 4개의 기초 실습을 통해 `VideoCapture`/`VideoWriter` 컨텍스트 관리, 키프레임 샘플링, MOG2 배경 차분, Head/Headless 통합 루프를 익힙니다.

```mermaid
flowchart LR
    A["L1_01 코덱·메타"] --> B["L1_02 키프레임 샘플링"]
    B --> C["L1_03 MOG2 배경 차분"]
    C --> D["L1_04 Head/Headless 루프"]
```

## 실습 목록

| 번호 | 스크립트 (`.py`) | 노트북 (`.ipynb`) | 핵심 내용 |
| :--- | :--- | :--- | :--- |
| **L1-01** | [L1_01_video_read_write_codec.py](./L1_01_video_read_write_codec.py) | [L1_01_video_read_write_codec.ipynb](./L1_01_video_read_write_codec.ipynb) | `conveyor_3s.mp4` 메타 조회 및 MP4 복사 |
| **L1-02** | [L1_02_fps_keyframe_sampling.py](./L1_02_fps_keyframe_sampling.py) | [L1_02_fps_keyframe_sampling.ipynb](./L1_02_fps_keyframe_sampling.ipynb) | 일정 간격 키프레임 추출 및 2x2 썸네일 그리드 |
| **L1-03** | [L1_03_bg_subtraction_mog2.py](./L1_03_bg_subtraction_mog2.py) | [L1_03_bg_subtraction_mog2.ipynb](./L1_03_bg_subtraction_mog2.ipynb) | MOG2 전경 마스크 추출 및 모폴로지 정제 |
| **L1-04** | [L1_04_video_head_vs_headless_loop.py](./L1_04_video_head_vs_headless_loop.py) | [L1_04_video_head_vs_headless_loop.ipynb](./L1_04_video_head_vs_headless_loop.ipynb) | GUI(`imshow+q`)와 Headless(MP4 저장+로그) 통합 루프 |
