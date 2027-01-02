> 상위 허브: [ch06_video_and_streaming](../README.md)

# Chapter 06 · L2_practice: 스트리밍 아키텍처 실습

I/O 병목을 줄이는 Producer-Consumer 멀티스레드 큐 구조와 GUI 없는 서버 환경에서 영상을 브라우저로 중계하는 FastAPI MJPEG 뷰어를 구현합니다.

```mermaid
flowchart LR
    V["conveyor_3s.mp4"] --> T["L2_01 ThreadedStreamReader"]
    V --> W["L2_02 FastAPI MJPEG Viewer"]
    T --> S["지연·드롭 통계 JSON"]
    W --> M["/health, /frame.jpg, /stream.mjpg"]
```

## 실습 목록

| 번호 | 스크립트 | 핵심 기능 | 실행 옵션 |
| :--- | :--- | :--- | :--- |
| **L2-01** | [L2_01_multithread_stream_reader.py](./L2_01_multithread_stream_reader.py) | `threading` + 유한 `queue.Queue` Producer-Consumer 리더 | `--queue-size`, `--consumer-delay-ms`, `--view-mode` |
| **L2-02** | [L2_02_headless_mjpeg_web_viewer.py](./L2_02_headless_mjpeg_web_viewer.py) | FastAPI `/health`, `/`, `/frame.jpg`, `/stream.mjpg` | 기본 self-check, `--serve` (Uvicorn) |
