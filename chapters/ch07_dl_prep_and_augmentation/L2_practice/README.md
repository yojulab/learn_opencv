> 상위 허브: [ch07_dl_prep_and_augmentation](../README.md)

# Chapter 07 · L2_practice: 동기 증강 및 데이터셋 EDA

AlbumentationsX(`pip install albumentationsx`, `import albumentations as A`)의 `BboxParams(coord_format="coco", min_visibility=0.3)`로 이미지와 바운딩 박스를 동기 증강하고, `coco_instances.json`과 `yolo/` 라벨 폴더의 품질 결함을 자동 진단합니다.

> **왜 `L2_practice` 단계가 필요한가**: `L1`처럼 이미지에만 증강을 걸거나 일부 샘플만 눈으로 보면 박스 좌표 불일치·라벨 누락이 학습셋에 남습니다. 동기 증강·EDA 자동 진단으로 해결하되, 비디오 기반 대량 데이터 생성은 **`L3_advanced` CLI**로 확장합니다.

```mermaid
flowchart LR
    D["coco_instances.json + yolo/"] --> A["L2_01 박스 동기 증강"]
    D --> B["L2_02 EDA 품질 진단"]
    A --> C["Contact Sheet PNG"]
    B --> E["JSON + Markdown 리포트"]
```

## 실습 목록

| 번호 | 스크립트 | 사용 이유 & 핵심 기능 (한계·보완) | 주요 산출물 |
| :--- | :--- | :--- | :--- |
| **L2-01** | [L2_01_albumentations_bbox_pipeline.py](./L2_01_albumentations_bbox_pipeline.py) | 이미지·박스 좌표 불일치 방지용 동기 증강 (과도한 변형 시 라벨 왜곡, 시트 검수 필수) | `L2_01_bbox_contact_sheet.png`, `L2_01_bbox_aug_manifest.json` |
| **L2-02** | [L2_02_dataset_eda_validator.py](./L2_02_dataset_eda_validator.py) | 학습 실패 원인 사전 차단용 누락·초소형·이탈·불균형 진단 (오분류 클래스 자체는 미검출) | `L2_02_eda_report.json`, `L2_02_eda_report.md` |
