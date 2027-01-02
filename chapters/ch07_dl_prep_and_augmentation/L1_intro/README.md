> 상위 허브: [ch07_dl_prep_and_augmentation](../README.md)

# Chapter 07 · L1_intro: 딥러닝 전처리 기초 실습

Jupytext `# %%` 셀 기반으로 작성된 5개의 기초 실습을 통해 텐서 정규화, YOLO Letterbox 패딩 및 역변환, AlbumentationsX(`pip install albumentationsx`, `import albumentations as A`) 기본 증강, COCO↔YOLO 박스 변환, 라벨 오버레이 시각화를 익힙니다.

> **왜 `L1_intro` 단계가 필요한가**: 전처리 수식과 박스 좌표계를 검증하지 않고 바로 학습을 돌리면 채널 반전·찌그러진 리사이즈·좌표 오차가 조용히 모델 성능을 떨어뜨립니다. 왕복 변환을 먼저 확인하고 **`L2_practice`**에서 동기 증강·EDA로 확장합니다.

```mermaid
flowchart LR
    A["L1_01 HWC->CHW"] --> B["L1_02 Letterbox"]
    B --> C["L1_03 AlbumentationsX"]
    C --> D["L1_04 COCO<->YOLO"]
    D --> E["L1_05 오버레이 시각화"]
```

## 실습 목록

| 번호 | 스크립트 (`.py`) | 노트북 (`.ipynb`) | 사용 이유 & 핵심 내용 (한계·보완) |
| :--- | :--- | :--- | :--- |
| **L1-01** | [L1_01_hwc_chw_normalize_tensor.py](./L1_01_hwc_chw_normalize_tensor.py) | [L1_01_hwc_chw_normalize_tensor.ipynb](./L1_01_hwc_chw_normalize_tensor.ipynb) | PyTorch 입력 규격 불일치 방지용 `BGR→RGB`, `HWC→CHW`, 정규화 (mean/std 오매칭 주의) |
| **L1-02** | [L1_02_yolo_letterbox_padding.py](./L1_02_yolo_letterbox_padding.py) | [L1_02_yolo_letterbox_padding.ipynb](./L1_02_yolo_letterbox_padding.ipynb) | 비율 왜곡 방지용 Letterbox 패딩 및 역변환 왕복 검증 (과도한 패딩 비율 주의) |
| **L1-03** | [L1_03_albumentations_basic.py](./L1_03_albumentations_basic.py) | [L1_03_albumentations_basic.ipynb](./L1_03_albumentations_basic.ipynb) | 소량 데이터 일반화용 `AlbumentationsX` 기하·조도 증강 (박스 동기화는 `L2_01` 참조) |
| **L1-04** | [L1_04_coco_yolo_bbox_convert.py](./L1_04_coco_yolo_bbox_convert.py) | [L1_04_coco_yolo_bbox_convert.ipynb](./L1_04_coco_yolo_bbox_convert.ipynb) | 프레임워크 간 라벨 호환용 COCO↔YOLO 좌표 왕복 변환 (이미지 크기 누락 시 오차) |
| **L1-05** | [L1_05_bbox_mask_overlay_viz.py](./L1_05_bbox_mask_overlay_viz.py) | [L1_05_bbox_mask_overlay_viz.ipynb](./L1_05_bbox_mask_overlay_viz.ipynb) | 라벨 좌표·마스크 오류 조기 발견용 오버레이 육안 검수 (대량 감사는 EDA 연계) |
