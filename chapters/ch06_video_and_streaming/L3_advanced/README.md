> 상위 허브: [ch06_video_and_streaming](../README.md)

# Chapter 06 · L3_advanced: 심화 과제

MOG2 전경 면적 임계값을 기반으로 실제 움직임이 감지된 구간만 이벤트 클립 MP4로 저장하고, 최고 피크 스냅샷 PNG와 이벤트 타임라인 JSON 로그를 남기는 자동 레코더를 구현합니다.

```mermaid
flowchart LR
    IN["입력 비디오"] --> MOG2["MOG2 전경 분할"]
    MOG2 --> THR{"면적 >= 임계값?"}
    THR -- "예" --> REC["클립 MP4 + 스냅샷 PNG + 로그 JSON"]
    THR -- "아니오" --> SKIP["프레임 스킵"]
```

## 심화 과제 목록

| 번호 | 스크립트 | 핵심 기능 | 주요 산출물 |
| :--- | :--- | :--- | :--- |
| **L3-03** | [L3_03_motion_event_recorder.py](./L3_03_motion_event_recorder.py) | 모션 면적 임계값 기반 이벤트 클립 녹화기 | `L3_03_motion_event_clip.mp4`, `L3_03_motion_peak_snapshot.png`, `L3_03_motion_events.json` |
