> 상위 허브: [ch06_video_and_streaming](../README.md)

# Chapter 06 · L2_practice: 스트리밍 아키텍처 실습

I/O 병목을 줄이는 Producer-Consumer 멀티스레드 큐 구조와 GUI 없는 서버 환경에서 영상을 브라우저로 중계하는 FastAPI MJPEG 뷰어를 구현합니다.

> **왜 `L2_practice` 단계가 필요한가**: `L1` 단일 스레드 루프는 추론·처리 지연 시 버퍼 적체와 원격 관제 불가를 겪습니다. 스레드 큐·MJPEG 웹 중계로 해결하되, 상시 녹화 디스크 폭증 문제는 **`L3_advanced` 이벤트 레코더**로 보완합니다.

```mermaid
flowchart LR
    V["conveyor_3s.mp4"] --> T["L2_01 ThreadedStreamReader"]
    V --> W["L2_02 FastAPI MJPEG Viewer"]
    T --> S["지연·드롭 통계 JSON"]
    W --> M["/health, /frame.jpg, /stream.mjpg"]
```

## 실습 목록

| 번호 | 스크립트 | 사용 이유 & 핵심 기능 (한계·보완) | 실행 옵션 |
| :--- | :--- | :--- | :--- |
| **L2-01** | [L2_01_multithread_stream_reader.py](./L2_01_multithread_stream_reader.py) | 디코딩 지연·메모리 폭주 방지용 유한 큐 Producer-Consumer (CPU 병목은 멀티프로세스 권장) | `--queue-size`, `--consumer-delay-ms`, `--view-mode` |
| **L2-02** | [L2_02_headless_mjpeg_web_viewer.py](./L2_02_headless_mjpeg_web_viewer.py) | Headless 서버 원격 관제용 FastAPI MJPEG 스트리밍 (대규모 동시접속 시 WebRTC/HLS 검토) | 기본 self-check, `--serve` (Uvicorn) |
