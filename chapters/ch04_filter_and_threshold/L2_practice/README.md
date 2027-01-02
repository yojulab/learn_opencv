# Chapter 04 — L2 실무 실습 (`L2_practice`)

> 상위 허브: [Chapter 04 README](../README.md) | 저장소 루트: [learn_opencv README](../../../README.md)

필터 커널 크기별 PSNR과 처리 지연시간(ms)을 정량 벤치마킹하고, 역광·저조도 영상(`lowlight_backlit_part.png`)을 전처리→적응형 이진화 파이프라인으로 정제합니다.

## 실무 처리 흐름

```mermaid
flowchart LR
    NOISY["noisy_part.png"] --> BENCH["커널 크기별 PSNR & ms 벤치"]
    LOW["lowlight_backlit_part.png"] --> DEN["노이즈 제거 (Gaussian/Bilateral)"]
    DEN --> ADAPT["Adaptive Threshold"]
    ADAPT --> GRID["2x2 비교 패널 + JSON"]
```

## 파일 목록

| 번호 | 스크립트 | 입력 자산 | 핵심 기능 | 주요 산출물 (`outputs/ch04/`) |
| :---: | :--- | :--- | :--- | :--- |
| 01 | [L2_01_filter_speed_quality_bench.py](./L2_01_filter_speed_quality_bench.py) | `reference_clean_part.png`, `noisy_part.png` | 커널 크기별 필터 PSNR·처리 시간(ms) Markdown/JSON 리포트 | `l2_01_filter_bench.json`, `l2_01_filter_bench.md`, `l2_01_bench_visual.png` |
| 02 | [L2_02_uneven_light_binarizer.py](./L2_02_uneven_light_binarizer.py) | `lowlight_backlit_part.png` | 노이즈 제거 → 적응형 이진화 2x2 비교 그리드 | `l2_02_uneven_light_grid.png`, `l2_02_stats.json` |
