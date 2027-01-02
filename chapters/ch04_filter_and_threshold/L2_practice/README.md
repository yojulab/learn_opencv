# Chapter 04 — L2 실무 실습 (`L2_practice`)

> 상위 허브: [Chapter 04 README](../README.md) | 저장소 루트: [learn_opencv README](../../../README.md)

필터 커널 크기별 PSNR과 처리 지연시간(ms)을 정량 벤치마킹하고, 역광·저조도 영상(`lowlight_backlit_part.png`)을 전처리→적응형 이진화 파이프라인으로 정제합니다.

> **왜 `L2_practice` 단계가 필요한가**: `L1`의 시각 비교만으로는 실시간 생산 라인의 지연시간 예산(ms)과 화질(PSNR) 균형점을 근거 있게 선정하기 어렵습니다. 정량 벤치마크로 해결하되, 이진 마스크 잡티·구멍 정제는 **Ch.05 모폴로지**로 연결합니다.

## 실무 처리 흐름

```mermaid
flowchart LR
    NOISY["noisy_part.png"] --> BENCH["커널 크기별 PSNR & ms 벤치"]
    LOW["lowlight_backlit_part.png"] --> DEN["노이즈 제거 (Gaussian/Bilateral)"]
    DEN --> ADAPT["Adaptive Threshold"]
    ADAPT --> GRID["2x2 비교 패널 + JSON"]
```

## 파일 목록

| 번호 | 스크립트 | 입력 자산 | 사용 이유 & 핵심 기능 (한계·보완) | 주요 산출물 (`outputs/ch04/`) |
| :---: | :--- | :--- | :--- | :--- |
| 01 | [L2_01_filter_speed_quality_bench.py](./L2_01_filter_speed_quality_bench.py) | `reference_clean_part.png`, `noisy_part.png` | 라인 속도 대비 최적 필터 선정용 PSNR·ms 리포트 (CPU 단일 기준, 해상도별 재측정 필요) | `l2_01_filter_bench.json`, `l2_01_filter_bench.md`, `l2_01_bench_visual.png` |
| 02 | [L2_02_uneven_light_binarizer.py](./L2_02_uneven_light_binarizer.py) | `lowlight_backlit_part.png` | 역광·그림자 영상의 안정적 분리 (배경 반점은 후속 모폴로지로 제거) | `l2_02_uneven_light_grid.png`, `l2_02_stats.json` |
