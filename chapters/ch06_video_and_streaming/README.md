> 상위 허브: [learn_opencv](../../README.md)

# Chapter 06: 비디오 처리 및 스트리밍 (Video & Streaming)

동영상 파일 입출력·코덱 관리부터 FPS 키프레임 샘플링, MOG2 배경 차분, 멀티스레드 Producer-Consumer 스트림 리더, Headless FastAPI MJPEG 웹 뷰어, 모션 이벤트 레코더까지 영상 스트리밍 파이프라인의 핵심을 단계별로 학습합니다.

### 왜 배우는가 · 현업 적용 예시 · 이전 한계와 해결

| 기법/기능 | 사용 이유 & 업무 예시 | 이전 방식의 한계 → 해결점 | 부족한 점(주의/보완) |
| :--- | :--- | :--- | :--- |
| **키프레임·`MOG2` 배경 차분** | 중복 연산 절감 및 움직이는 전경 객체 분리 (컨베이어 물류·침입 감지) | 단일 정적 기준(`absdiff`)은 서서히 변하는 조명·그림자에 취약 → 적응형 배경 모델 적용 | 카메라 흔들림·급격한 조도 변화 시 오탐 → 모폴로지·면적 임계값 병행 |
| **멀티스레드 유한 큐 리더** | I/O 디코딩 병목·메모리 폭주 방지 (고FPS 실시간 공정 카메라) | 단일 스레드 루프는 처리 지연 시 버퍼 적체·지연 누적 → Producer-Consumer 분리 | 큐 포화 시 드롭 정책 설계 필요, GIL로 CPU 병목 연산은 별도 프로세스 권장 |
| **FastAPI MJPEG 웹 뷰어** | GUI 없는 서버·컨테이너 영상 실시간 관제 (원격 모니터링 대시보드) | Headless 환경에서 `cv2.imshow()` 실행 불가 → HTTP multipart JPEG 스트림 중계 | 압축 효율이 낮아 다수 접속·고해상도 대역폭 부담 → 운영 시 WebRTC/HLS 검토 |
| **모션 이벤트 자동 녹화** | 의미 있는 움직임 구간만 선별 저장 (저장소 절감·사후 결함 리뷰) | 상시 녹화는 디스크 낭비·탐색 어려움 → 면적 임계값 기반 클립·피크 스냅샷·로그 저장 | 어떤 물체/결함인지 클래스 구분 불가 → **Ch.07 딥러닝 전처리·검출** 연계 |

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
