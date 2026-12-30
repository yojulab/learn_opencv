# `learn_opencv` 실습 데이터셋 안내 (`data/`)

오프라인·결정론적(`seed=42`) 실습을 위해 `python -m shared.lecture_data`로 생성된 표준 자산입니다.

| 파일 경로 | 형식 | 설명 | 사용 챕터 |
| :--- | :--- | :--- | :--- |
| `sequences/conveyor_mot_frames.npz` | NumPy NPZ | 30프레임(`96x96x3`) RGB 다중 객체 시퀀스, 배경 템플릿(`bg_gray`), 카메라 지터(`jitter_xy`), 아핀 보정 행렬(`affine_cmc`) | Ch01, Ch02, Ch03 |
| `sequences/mot_detections_and_gt.json` | JSON | 고/저신뢰도 검출 박스(가려짐·미검출·FP 포함), GT 트랙, 가상선(`virtual_line`), 다각형 ROI(`roi_polygon`) | Ch01, Ch02, Ch03 |
| `poses/worker_keypoints_seq.json` | JSON | 작업자 17개 관절(`walk` → `intrusion` → `fall`) 24프레임 시퀀스, HOTA/IDF1 로그, Cam-A/Cam-B Re-ID 타임스탬프 로그 | Ch04 |
| `outputs/` | (`.gitignore`) | 실행 중 생성되는 리포트 JSON/JSONL 및 시각화 PNG 산출물 | Ch01–Ch04 |

## 재생성 명령

```bash
python -m shared.lecture_data
```
