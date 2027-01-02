# Chapter 06: 비디오 처리 및 스트리밍

## 기술 사용 이유 · 실무 업무 예시 · 한계와 보완

| 기술 / 패턴 | 사용 이유 & 실무 업무 예시 | 이전 방식 한계 → 해결점 | 부족한 점(한계) & 다음 연결 |
| :--- | :--- | :--- | :--- |
| **키프레임 · `MOG2` 배경 차분** | 연산 절감·이동 전경 분리 (컨베이어 물류·침입 감지) | 정적 `absdiff` 조명 변화 취약 → 적응형 배경 모델 적용 | 카메라 흔들림·급변 조도 오탐, 클래스 구분 불가 |
| **멀티스레드 유한 큐 리더** | I/O 병목·메모리 폭주 방지 (고FPS 공정 라인 카메라) | 단일 스레드 지연 누적·드롭 → Producer-Consumer 분리 | CPU 병목은 멀티프로세스 권장, 큐 드롭 정책 필요 |
| **FastAPI MJPEG · 이벤트 녹화** | 무인 서버 실시간 관제·용량 절감 (스마트팩토리 CCTV) | Headless `imshow` 불가·상시 녹화 낭비 → 웹 중계·임계값 클립 | 다중 접속 시 대역폭 부담 → **Ch.07 딥러닝 전처리** |

## 학습 목표

1. `shared.video_io`의 컨텍스트 매니저(`open_video_capture`, `open_video_writer`, `read_video_meta`)로 리소스 누수 없이 영상을 읽고 쓸 수 있다.
2. FPS 기반 키프레임 샘플링과 MOG2 배경 차분을 활용해 전경 이동 객체를 안정적으로 분리할 수 있다.
3. 유한 큐(`queue.Queue`) 기반 멀티스레드 Producer-Consumer 패턴으로 디코딩 지연과 프레임 드롭을 계측할 수 있다.
4. Headless 서버 환경에서 FastAPI MJPEG 엔드포인트(`/health`, `/`, `/frame.jpg`, `/stream.mjpg`)로 실시간 영상을 미리 볼 수 있다.
5. 모션 면적 임계값 기반의 이벤트 레코더 심화 과제를 통해 클립·스냅샷·JSON 로그를 통합 생성할 수 있다.

## 실습 구성

| 단계 | 파일 | 설명 |
| :--- | :--- | :--- |
| L1-01 | `chapters/ch06_video_and_streaming/L1_intro/L1_01_video_read_write_codec.py` | 비디오 메타데이터 조회 및 MP4 복사 |
| L1-02 | `chapters/ch06_video_and_streaming/L1_intro/L1_02_fps_keyframe_sampling.py` | 간격 기반 키프레임 샘플링 및 2x2 그리드 |
| L1-03 | `chapters/ch06_video_and_streaming/L1_intro/L1_03_bg_subtraction_mog2.py` | MOG2 배경 차분 및 모폴로지 정제 |
| L1-04 | `chapters/ch06_video_and_streaming/L1_intro/L1_04_video_head_vs_headless_loop.py` | Head(`imshow+q`) vs Headless(MP4 저장+로그) 루프 |
| L2-01 | `chapters/ch06_video_and_streaming/L2_practice/L2_01_multithread_stream_reader.py` | Producer-Consumer 멀티스레드 스트림 리더 |
| L2-02 | `chapters/ch06_video_and_streaming/L2_practice/L2_02_headless_mjpeg_web_viewer.py` | FastAPI MJPEG 스트리밍 웹 뷰어 |
| L3-03 | `chapters/ch06_video_and_streaming/L3_advanced/L3_03_motion_event_recorder.py` | 모션 면적 임계값 이벤트 레코더 |

## 실행 예시

```bash
python3 chapters/ch06_video_and_streaming/L1_intro/L1_01_video_read_write_codec.py --view-mode headless
python3 chapters/ch06_video_and_streaming/L2_practice/L2_01_multithread_stream_reader.py --queue-size 6
python3 chapters/ch06_video_and_streaming/L2_practice/L2_02_headless_mjpeg_web_viewer.py
python3 chapters/ch06_video_and_streaming/L3_advanced/L3_03_motion_event_recorder.py --area-threshold 1200
```

MJPEG 웹 뷰어 서버를 직접 기동하려면 `--serve` 옵션을 추가합니다.

```bash
python3 chapters/ch06_video_and_streaming/L2_practice/L2_02_headless_mjpeg_web_viewer.py --serve --port 8000
```
