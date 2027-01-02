> 상위 허브: [ch07_dl_prep_and_augmentation](../README.md)

# Chapter 07 · L3_advanced: 심화 과제

동영상에서 키프레임을 샘플링하고 노이즈 저감·CLAHE 대비 개선과 AlbumentationsX(`pip install albumentationsx`, `import albumentations as A`) 증강을 적용해 학습용 이미지 데이터셋과 요약 리포트를 자동 생성하는 CLI를 구현합니다.

```mermaid
flowchart LR
    V["입력 비디오"] --> S["프레임 샘플링"]
    S --> E["CLAHE + Denoise"]
    E --> A["AlbumentationsX 증강"]
    A --> O["데이터셋 폴더 + 요약 JSON/PNG"]
```

## 심화 과제 목록

| 번호 | 스크립트 | 핵심 기능 | 주요 산출물 |
| :--- | :--- | :--- | :--- |
| **L3-03** | [L3_03_video_to_dataset_cli.py](./L3_03_video_to_dataset_cli.py) | 비디오 → 전처리 → 증강 데이터셋 내보내기 CLI | `L3_03_video_dataset/`, `L3_03_dataset_summary.json`, `L3_03_dataset_summary.png` |
