# Chapter 05 — L2 실무 실습 (`L2_practice`)

> 상위 허브: [Chapter 05 README](../README.md) | 저장소 루트: [learn_opencv README](../../../README.md)

윤곽선 기반 자동 ROI 크롭 및 좌표 JSON 저장 파이프라인과, 정상 기준 영상 대비 차영상(`absdiff`) + 모폴로지 결함 박스 검출기를 제공합니다.

> **왜 `L2_practice` 단계가 필요한가**: `L1`은 개별 기법 시각화이므로 실제 외관 검사 산출물(ROI PNG·결함 JSON)이 남지 않습니다. 통합 파이프라인으로 해결하되, 위치·조명 변동과 연속 영상 처리는 **Ch.06 배경 차분·비디오**로 연결합니다.

## 실무 처리 흐름

```mermaid
flowchart LR
    CLEAN["reference_clean_part.png"] --> DIFF["cv2.absdiff"]
    DEF["defective_part.png"] --> DIFF
    DIFF --> TH["이진화 + 모폴로지"]
    TH --> BOX["결함 바운딩 박스 + JSON"]
```

## 파일 목록

| 번호 | 스크립트 | 입력 자산 | 사용 이유 & 핵심 기능 (한계·보완) | 주요 산출물 (`outputs/ch05/`) |
| :---: | :--- | :--- | :--- | :--- |
| 01 | [L2_01_part_contour_roi_pipeline.py](./L2_01_part_contour_roi_pipeline.py) | `reference_clean_part.png` | 고정 템플릿 한계를 넘는 자동 부품 ROI 추출·JSON 저장 (배경 잡음·겹침 시 오검출 주의) | `l2_01_roi_overview.png`, `l2_01_rois.json`, `rois/*.png` |
| 02 | [L2_02_reference_diff_defect.py](./L2_02_reference_diff_defect.py) | `reference_clean_part.png`, `defective_part.png` | 정상 기준 대비 스크래치·찍힘 위치·면적 정량화 (위치 오차·조명 변화 시 오탐 발생) | `l2_02_defect_grid.png`, `l2_02_defects.json` |
