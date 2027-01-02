> 상위 허브: [learn_opencv](../../README.md)

# Chapter 06: 비디오 처리 및 스트리밍 (Video & Streaming)

동영상 파일 입출력·코덱 관리부터 FPS 키프레임 샘플링, MOG2 배경 차분, 멀티스레드 Producer-Consumer 스트림 리더, Headless FastAPI MJPEG 웹 뷰어, 모션 이벤트 레코더까지 영상 스트리밍 파이프라인의 핵심을 단계별로 학습합니다.

```mermaid
flowchart LR
    L1["L1_intro: 기초 실습"] --> L2["L2_practice: 스트리밍 아키텍처"]
    L2 --> L3["L3_advanced: 심화 과제"]
```

## 단계별 학습 구성

| 단계 | 폴더 | 핵심 주제 | 대표 산출물 |
| :--- | :--- | :--- | :--- |
| **기초 실습** | [L1_intro](./L1_intro/README.md) | 코덱 메타, 키프레임, MOG2 배경 차분, Head/Headless 루프 | `L1_01_copied_conveyor.mp4`, `L1_03_mog2_grid.png` |
| **실무 응용** | [L2_practice](./L2_practice/README.md) | 멀티스레드 큐 리더, FastAPI MJPEG 웹 뷰어 | `L2_01_stream_stats.json`, `L2_02_mjpeg_preview.jpg` |
| **심화 과제** | [L3_advanced](./L3_advanced/README.md) | 모션 면적 임계값 이벤트 레코더 | `L3_03_motion_event_clip.mp4`, `L3_03_motion_events.json` |

## 참고 문서

- 챕터 이론 및 실행 가이드: [docs/ch06_video_and_streaming.md](../../docs/ch06_video_and_streaming.md)
