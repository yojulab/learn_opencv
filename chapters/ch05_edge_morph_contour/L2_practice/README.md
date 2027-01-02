# Chapter 05 — L2 실무 실습 (`L2_practice`)

> 상위 허브: [Chapter 05 README](../README.md) | 저장소 루트: [learn_opencv README](../../../README.md)

윤곽선 기반 자동 ROI 크롭 및 좌표 JSON 저장 파이프라인과, 정상 기준 영상 대비 차영상(`absdiff`) + 모폴로지 결함 박스 검출기를 제공합니다.

## 실무 처리 흐름

```mermaid
flowchart LR
    CLEAN["reference_clean_part.png"] --> DIFF["cv2.absdiff"]
    DEF["defective_part.png"] --> DIFF
    DIFF --> TH["이진화 + 모폴로지"]
    TH --> BOX["결함 바운딩 박스 + JSON"]
```

## 파일 목록

| 번호 | 스크립트 | 입력 자산 | 핵심 기능 | 주요 산출물 (`outputs/ch05/`) |
| :---: | :--- | :--- | :--- | :--- |
| 01 | [L2_01_part_contour_roi_pipeline.py](./L2_01_part_contour_roi_pipeline.py) | `reference_clean_part.png` | 자동 윤곽선 검출 → ROI 개별 PNG 크롭 + JSON 좌표 기록 | `l2_01_roi_overview.png`, `l2_01_rois.json`, `rois/*.png` |
| 02 | [L2_02_reference_diff_defect.py](./L2_02_reference_diff_defect.py) | `reference_clean_part.png`, `defective_part.png` | `absdiff` 차영상 + 모폴로지 정제 + 결함 박스·면적 JSON | `l2_02_defect_grid.png`, `l2_02_defects.json` |
