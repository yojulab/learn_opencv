> 상위 허브: [ch06_video_and_streaming](../README.md)

# Chapter 06 · L3_advanced: 심화 과제

MOG2 전경 면적 임계값을 기반으로 실제 움직임이 감지된 구간만 이벤트 클립 MP4로 저장하고, 최고 피크 스냅샷 PNG와 이벤트 타임라인 JSON 로그를 남기는 자동 레코더를 구현합니다.

> **왜 `L3_advanced` 단계가 필요한가**: `L2`의 실시간 스트림 중계만으로는 상시 녹화에 따른 디스크 낭비와 사후 이벤트 탐색 비용을 줄이지 못합니다. 모션 임계값 클립·스냅샷 자동화로 해결하되, 객체 클래스 구분은 **Ch.07 딥러닝 파이프라인**으로 연결합니다.

```mermaid
flowchart LR
    IN["입력 비디오"] --> MOG2["MOG2 전경 분할"]
    MOG2 --> THR{"면적 >= 임계값?"}
    THR -- "예" --> REC["클립 MP4 + 스냅샷 PNG + 로그 JSON"]
    THR -- "아니오" --> SKIP["프레임 스킵"]
```

## 심화 과제 목록

| 번호 | 스크립트 | 사용 이유 & 핵심 기능 (한계·보완) | 주요 산출물 |
| :--- | :--- | :--- | :--- |
| **L3-03** | [L3_03_motion_event_recorder.py](./L3_03_motion_event_recorder.py) | 저장소 절감·사후 리뷰 효율화용 이벤트 녹화기 (객체 종류 판별 불가, RTSP 재연결 보강 필요) | `L3_03_motion_event_clip.mp4`, `L3_03_motion_peak_snapshot.png`, `L3_03_motion_events.json` |
