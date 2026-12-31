# ch01. 윤곽선 도형 · 차선 · Haar Cascade 검출 & HSV/CamShift 단일 추적 (입문 기초 2)

## 1. 학습 목표
- **Contour 도형 분류**: `data/images/shapes.png`에서 윤곽선·다각형 근사(`approxPolyDP`)와 원형도로 삼각형/사각형/원을 구분합니다.
- **차선 검출 (HoughP)**: Canny 에지 + 삼각 ROI 마스크 + Probabilistic Hough Lines로 도로 차선 선분을 검출합니다.
- **Haar Cascade 얼굴 검출**: `data/haar_cascades/haarcascade_frontalface_default.xml`을 로드해 `data/images/faces.jpg`에서 얼굴을 검출합니다.
- **HSV `inRange` & CamShift 단일 객체 추적**: 색상 마스크 기반 단일 추적의 장점과 한계(가려짐·유사색 충돌)를 확인하여 다음 단원(`ch02_classic_motion_kalman_sort`)의 필요성을 체감합니다.

## 2. 실습 데이터 (`data/`)
| 경로 | 설명 |
| :--- | :--- |
| `data/images/shapes.png` | Contour 다각형 도형 분류 실습 이미지 |
| `data/images/faces.jpg` | Haar Cascade 다중 얼굴 검출 이미지 |
| `data/haar_cascades/haarcascade_frontalface_default.xml` | OpenCV 사전 학습 Haar 얼굴 분류기 XML |
| `data/videos/roadway_01.mp4` / `data/images/sudoku.jpg` | 차선·직선 검출(Hough) 입력 자산 |
| `data/sequences/conveyor_mot_frames.npz` | HSV/CamShift 단일 객체 추적 시퀀스 |

## 3. 고전/기초 vs 심화/실무 및 타 저장소 상호 연계
| 구분 | 본 챕터(`learn_opencv/ch01`) | 연계 챕터 |
| :--- | :--- | :--- |
| **에지·허프 수학** | Canny + 삼각 ROI + `HoughLinesP` 응용 | `learn_computervision/ch02_classic_edge_morphology_homography` (`data/images/lines.png`) |
| **다음 단계 (MOT)** | 단일 HSV/CamShift 추적 | `learn_opencv/ch02_classic_motion_kalman_sort` (칼만 필터 + 헝가리안 다중 추적) |

## 4. 초급 / 전문가 코드 설명
- **`01_beginner.py`**: Contour 도형 개수, Haar 얼굴 검출, 빨강 타깃 HSV `inRange` 추적 프레임 수를 최소 코드로 확인합니다.
- **`02_expert.py`**: Pydantic 설정(`FoundationDetectionConfig`)으로 도형별 카운트, 차선 선분 수, Haar 얼굴 검출, CamShift 이동 변위(px)를 계산하고 `data/outputs/ch01_detection_and_camshift_grid.png`로 저장합니다.
- **`lab_minimal.ipynb`**: 4셀 경량 노트북으로 입문·전문가 함수를 비교 실행합니다.

## 5. 기능별 독립 실행 스크립트 (`step01` ~ `step04`)
| 파일 | 핵심 기능 | 직접 실행 명령 |
| :--- | :--- | :--- |
| `step01_contour_polygon_shapes.py` | `shapes.png` 외곽선 추출 및 `approxPolyDP` 꼭짓점·원형도 기반 도형 분류 | `python chapters/ch01_foundation_contour_cascade_and_hsv_tracking/step01_contour_polygon_shapes.py` |
| `step02_road_lane_roi_houghp.py` | Canny 에지 + 삼각 차로 ROI 마스킹 + `HoughLinesP` 선분 검출(OpenCV 4/5 호환) | `python chapters/ch01_foundation_contour_cascade_and_hsv_tracking/step02_road_lane_roi_houghp.py` |
| `step03_face_detection_haar.py` | `faces.jpg` Haar Cascade 얼굴 검출(OpenCV 5.x/무설치 피부색 폴백 포함) | `python chapters/ch01_foundation_contour_cascade_and_hsv_tracking/step03_face_detection_haar.py` |
| `step04_hsv_inrange_and_camshift.py` | `conveyor_mot_frames.npz` 적색 HSV `inRange` + CamShift/무게중심 단일 추적 | `python chapters/ch01_foundation_contour_cascade_and_hsv_tracking/step04_hsv_inrange_and_camshift.py` |

## 6. Docker & 로컬 실행 방법
```bash
python chapters/ch01_foundation_contour_cascade_and_hsv_tracking/01_beginner.py
python chapters/ch01_foundation_contour_cascade_and_hsv_tracking/02_expert.py
pytest chapters/ch01_foundation_contour_cascade_and_hsv_tracking/test_ch01.py -v

# 파트 공통 Docker 컨테이너 (part2_dl_app, 실제 cv2 사용)
docker exec -w /apps/learn_opencv part2_dl_app pytest chapters/ch01_foundation_contour_cascade_and_hsv_tracking/test_ch01.py -v
```
