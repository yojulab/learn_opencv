> 상위 허브: [ch07_dl_prep_and_augmentation](../README.md)

# Chapter 07 · L3_advanced: 심화 과제

동영상에서 키프레임을 샘플링하고 노이즈 저감·CLAHE 대비 개선과 AlbumentationsX(`pip install albumentationsx`, `import albumentations as A`) 증강을 적용해 학습용 이미지 데이터셋과 요약 리포트를 자동 생성하는 CLI를 구현합니다.

> **왜 `L3_advanced` 단계가 필요한가**: `L2`는 이미 준비된 이미지·라벨만 다룹니다. 실제 현장에서는 촬영 동영상에서 프레임 추출→대비 개선→증강 데이터셋 구축까지 한 번의 CLI로 자동화해야 하므로 본 단계를 추가했습니다. 단, 라벨링(Label Studio)·실촬영 도메인 갭 해소는 후속 MLOps 단계로 이어집니다.

```mermaid
flowchart LR
    V["입력 비디오"] --> S["프레임 샘플링"]
    S --> E["CLAHE + Denoise"]
    E --> A["AlbumentationsX 증강"]
    A --> O["데이터셋 폴더 + 요약 JSON/PNG"]
```

## 심화 과제 목록

| 번호 | 스크립트 | 사용 이유 & 핵심 기능 (한계·보완) | 주요 산출물 |
| :--- | :--- | :--- | :--- |
| **L3-03** | [L3_03_video_to_dataset_cli.py](./L3_03_video_to_dataset_cli.py) | 촬영 영상의 수동 전처리 병목 해소용 자동 데이터셋 CLI (중복 프레임 제거·자동 라벨링은 별도) | `L3_03_video_dataset/`, `L3_03_dataset_summary.json`, `L3_03_dataset_summary.png` |
