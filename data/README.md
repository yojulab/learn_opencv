# `data/` — 합성 샘플 자산 생성기 및 데이터 구조 안내

> 상위 허브: [README.md](../README.md) | 실습 코드: [chapters/README.md](../chapters/README.md)

`data/` 디렉터리는 외부 대용량 다운로드나 인터넷 연결 없이 전 챕터(`ch01`~`ch07`)를 즉시 재현할 수 있도록 **`generate_synthetic_assets.py`** 스크립트를 제공합니다.

## 1. 합성 자산 생성 흐름

```mermaid
flowchart LR
    GEN["generate_synthetic_assets.py"] --> IMG["data/samples/*.png (부품·계기판·결함)"]
    GEN --> VID["data/samples/conveyor_3s.mp4 (45프레임)"]
    GEN --> ANN["data/samples/annotations/ (COCO·YOLO)"]
```

## 2. 생성 산출물 목록 (`data/samples/`)

| 경로 | 형식 | 설명 | 주요 사용 챕터 |
| :--- | :--- | :--- | :--- |
| `data/samples/lowlight_backlit_part.png` | PNG | 저조도·역광 반사·4색 마커·스크래치가 포함된 공정 부품 | `ch01`, `ch03` |
| `data/samples/tilted_panel.png` | PNG | 기울어진 사각형 계기판/문서 이미지 | `ch02` |
| `data/samples/panel_corners.json` | JSON | `tilted_panel.png`의 4개 코너 좌표 메타데이터 | `ch02` |
| `data/samples/roi_templates.json` | JSON | 일괄 ROI 크롭 좌표 템플릿 | `ch02` |
| `data/samples/noisy_part.png` | PNG | 가우시안 + 소금후추 노이즈 혼합 부품 이미지 | `ch04` |
| `data/samples/reference_clean_part.png` | PNG | 정상 기준 부품 이미지 (차영상 결함 탐지용) | `ch05` |
| `data/samples/defective_part.png` | PNG | 스크래치·찍힘 결함이 있는 부품 이미지 | `ch05` |
| `data/samples/batch_parts/part_01..04.png` | PNG (4장) | 배치 감사·일괄 변환·증강 실습용 이미지 | `ch01`, `ch02`, `ch07` |
| `data/samples/conveyor_3s.mp4` | MP4 | 3초(15fps, 45프레임) 이동 객체 합성 동영상 | `ch06`, `ch07` |
| `data/samples/annotations/` | JSON / TXT / YAML | COCO JSON(EDA 결함 케이스 포함), YOLO TXT 및 `data.yaml` | `ch07` |

## 3. 생성 및 재생성 명령

```bash
python data/generate_synthetic_assets.py
```

> `outputs/` 디렉터리는 실행 중 생성되는 임시 리포트·이미지 산출물 경로이며 `.gitignore`로 추적에서 제외됩니다.
