"""외부 파일 없이 전 챕터 실행 가능한 합성 샘플 자산 생성기.

생성 산출물 (`data/samples/`):
1. lowlight_backlit_part.png  : 저조도·역광·컬러 마커·스크래치 공정 부품 이미지
2. tilted_panel.png           : 기울어진 사각형 계기판/문서 이미지 + panel_corners.json
3. roi_templates.json         : 일괄 ROI 크롭 좌표 템플릿
4. noisy_part.png             : 가우시안+소금후추 노이즈 혼합 부품 이미지
5. reference_clean_part.png   : 정상 기준 부품 이미지 (차영상 결함 탐지용)
6. defective_part.png         : 스크래치·찍힘 결함이 있는 부품 이미지
7. batch_parts/part_01..04.png: 배치 감사·증강용 이미지 4장
8. conveyor_3s.mp4            : 3초(15fps=45프레임) 이동 객체 합성 동영상
9. annotations/               : COCO JSON(EDA 결함 케이스 포함) 및 YOLO TXT + data.yaml
"""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np

# 이 스크립트(data/generate_synthetic_assets.py)의 상위-상위 폴더가 저장소 루트입니다.
REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLES_DIR = REPO_ROOT / "data" / "samples"
BATCH_DIR = SAMPLES_DIR / "batch_parts"
ANN_DIR = SAMPLES_DIR / "annotations"
YOLO_DIR = ANN_DIR / "yolo"


def _make_clean_part(width: int = 640, height: int = 480) -> np.ndarray:
    """정상 기준 부품 이미지((height, width, 3), uint8, BGR)를 합성합니다."""
    # np.full: (H, W, C) 순서로 어두운 회색(58) 배경을 생성합니다.
    img = np.full((height, width, 3), 58, dtype=np.uint8)
    # 미세 배경 격자
    for x in range(0, width, 40):
        cv2.line(img, (x, 0), (x, height), (68, 72, 78), 1)
    for y in range(0, height, 40):
        cv2.line(img, (0, y), (width, y), (68, 72, 78), 1)

    # 금속 부품 본체 (thickness=-1은 내부 채우기)
    cv2.rectangle(img, (110, 90), (530, 390), (165, 170, 175), -1)
    cv2.rectangle(img, (110, 90), (530, 390), (210, 215, 220), 3)

    # 4색 마커 (OpenCV는 RGB가 아닌 BGR 채널 순서!)
    cv2.circle(img, (190, 170), 34, (35, 35, 215), -1)   # red_cap (R=215)
    cv2.circle(img, (445, 170), 34, (45, 185, 55), -1)   # green_cap (G=185)
    cv2.circle(img, (190, 310), 34, (215, 95, 35), -1)   # blue_cap (B=215)
    cv2.circle(img, (445, 310), 34, (35, 210, 225), -1)  # yellow_cap (G+R)
    cv2.rectangle(img, (275, 195), (365, 285), (95, 98, 102), -1)
    cv2.circle(img, (320, 240), 22, (40, 40, 42), -1)
    return img


def _apply_lowlight_backlight(base: np.ndarray) -> np.ndarray:
    """좌측 저조도 그라데이션 + 우상단 가우시안 역광 반사 + 스크래치를 합성합니다."""
    h, w = base.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # 좌측은 0.42배로 어둡게, 우측은 0.97배로 밝아지는 선형 조명 불균일 모델
    grad = 0.42 + 0.55 * (xx / w)
    # 우상단(0.78w, 0.20h) 중심의 2D 가우시안 눈부심(glare) 맵
    glare = 0.85 * np.exp(-((xx - w * 0.78) ** 2 + (yy - h * 0.20) ** 2) / (2 * 95.0**2))
    # float32 연산 후 [0, 255]로 클리핑해 uint8 언더플로우/오버플로우를 방지합니다.
    out = np.clip(base.astype(np.float32) * grad[..., None] + glare[..., None] * 170.0, 0, 255)
    res = out.astype(np.uint8)
    cv2.line(res, (240, 130), (390, 155), (28, 28, 30), 3)
    return res


def _make_defective_part(base: np.ndarray) -> np.ndarray:
    """정상 부품 복사본에 스크래치(선), 찍힘(원), 이물질(사각형) 결함을 추가합니다."""
    img = base.copy()
    cv2.line(img, (235, 125), (395, 165), (25, 25, 25), 5)
    cv2.circle(img, (320, 330), 18, (30, 30, 30), -1)
    cv2.rectangle(img, (145, 215), (168, 258), (22, 22, 22), -1)
    return img


def _make_noisy_part(base: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """가우시안 노이즈(표준편차 16)와 소금·후추 임펄스 노이즈(1.2%)를 혼합합니다."""
    gauss = rng.normal(0.0, 16.0, size=base.shape)
    noisy = np.clip(base.astype(np.float32) + gauss, 0, 255).astype(np.uint8)
    h, w = noisy.shape[:2]
    n_sp = int(h * w * 0.012)
    ys = rng.integers(0, h, size=n_sp)
    xs = rng.integers(0, w, size=n_sp)
    # 절반은 흰 점(소금=255), 절반은 검은 점(후추=0)으로 주입합니다.
    noisy[ys[: n_sp // 2], xs[: n_sp // 2]] = 255
    noisy[ys[n_sp // 2 :], xs[n_sp // 2 :]] = 0
    return noisy


def _make_tilted_panel() -> tuple[np.ndarray, list[list[int]]]:
    """원근 투영(Perspective Transform)으로 기울어진 계기판과 4개 꼭짓점 좌표를 만듭니다."""
    w, h = 640, 480
    panel = np.full((260, 380, 3), 240, dtype=np.uint8)
    cv2.rectangle(panel, (10, 10), (370, 250), (35, 55, 95), 6)
    cv2.circle(panel, (125, 135), 78, (50, 75, 120), 4)
    cv2.line(panel, (125, 135), (175, 86), (25, 25, 210), 4)
    cv2.putText(panel, "PRESSURE", (220, 86), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (20, 30, 60), 2)
    cv2.putText(panel, "042.8 kPa", (215, 135), cv2.FONT_HERSHEY_SIMPLEX, 0.78, (15, 125, 65), 2)
    cv2.rectangle(panel, (218, 168), (344, 218), (40, 50, 80), 2)
    cv2.putText(panel, "OK", (262, 203), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (20, 130, 60), 2)

    # 좌상 -> 우상 -> 우하 -> 좌하(TL, TR, BR, BL) 순서의 대응점 4쌍
    src_pts = np.float32([[0, 0], [379, 0], [379, 259], [0, 259]])
    dst_pts = np.float32([[148, 86], [516, 124], [548, 392], [112, 356]])
    mat = cv2.getPerspectiveTransform(src_pts, dst_pts)
    bg = np.full((h, w, 3), 48, dtype=np.uint8)
    warped = cv2.warpPerspective(panel, mat, (w, h), borderValue=(48, 48, 48))
    # 마스크도 동일 행렬로 투영해 계기판 영역만 배경 위에 정확히 덮어씁니다.
    mask = np.zeros((260, 380), dtype=np.uint8)
    mask[:] = 255
    w_mask = cv2.warpPerspective(mask, mat, (w, h))
    bg[w_mask > 0] = warped[w_mask > 0]
    corners = [[int(p[0]), int(p[1])] for p in dst_pts]
    return bg, corners


def _make_conveyor_video(out_path: Path, fps: int = 15, seconds: int = 3) -> None:
    """컨베이어 벨트 위를 반대 방향으로 이동하는 객체 2개가 담긴 MP4 동영상을 생성합니다."""
    w, h = 480, 320
    n_frames = fps * seconds
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(out_path), fourcc, float(fps), (w, h))
    if not writer.isOpened():
        writer.release()
        raise RuntimeError(f"동영상 생성 실패: {out_path}")
    try:
        for idx in range(n_frames):
            frame = np.full((h, w, 3), 52, dtype=np.uint8)
            cv2.rectangle(frame, (0, 75), (w, 245), (76, 80, 88), -1)
            cv2.line(frame, (0, 75), (w, 75), (200, 200, 210), 2)
            cv2.line(frame, (0, 245), (w, 245), (200, 200, 210), 2)
            # 이동 벨트 눈금: 프레임 번호에 따라 x 오프셋을 밀어 속도감을 표현합니다.
            offset = (idx * 8) % 40
            for x in range(offset, w, 40):
                cv2.line(frame, (x, 78), (x, 242), (92, 96, 106), 1)
            # 이동 객체 2개 (초록 사각형 우측 이동, 빨간 원 좌측 이동)
            x1 = int(40 + idx * 8.5) % (w + 60) - 30
            cv2.rectangle(frame, (x1, 105), (x1 + 54, 159), (40, 185, 65), -1)
            x2 = int(w - (idx * 6.5)) % (w + 60) - 30
            cv2.circle(frame, (x2, 202), 26, (45, 75, 225), -1)
            cv2.putText(
                frame,
                f"F:{idx:02d}",
                (12, 28),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (235, 240, 250),
                2,
            )
            writer.write(frame)
    finally:
        # MP4 인덱스/헤더가 손상되지 않도록 반드시 release()로 닫습니다.
        writer.release()


def _make_batch_and_annotations(clean_part: np.ndarray, rng: np.random.Generator) -> None:
    """배치 이미지 4장과 COCO JSON / YOLO TXT 라벨(의도적 결함 포함)을 생성합니다."""
    BATCH_DIR.mkdir(parents=True, exist_ok=True)
    YOLO_DIR.mkdir(parents=True, exist_ok=True)

    categories = [
        {"id": 1, "name": "red_cap"},
        {"id": 2, "name": "green_cap"},
        {"id": 3, "name": "defect"},
    ]
    images_meta = []
    annotations = []
    ann_id = 1
    h, w = clean_part.shape[:2]

    for i in range(1, 5):
        img = clean_part.copy()
        # int16으로 변환 후 밝기 오프셋을 더해 uint8 래핑(255+1 -> 0) 오류를 방지합니다.
        shift = int(rng.integers(-18, 19))
        img = np.clip(img.astype(np.int16) + shift, 0, 255).astype(np.uint8)
        fname = f"part_{i:02d}.png"
        cv2.imwrite(str(BATCH_DIR / fname), img)
        images_meta.append({"id": i, "file_name": fname, "width": w, "height": h})

        if i < 4:
            # COCO 절대 픽셀 좌표: [x_min, y_min, width, height]
            boxes = [
                (1, [156, 136, 68, 68]),
                (2, [411, 136, 68, 68]),
            ]
            if i == 1:
                boxes.append((3, [235, 125, 160, 40]))
            if i == 2:
                # EDA 테스트용 초소형 박스 (2x2 px)
                boxes.append((3, [300, 300, 2, 2]))
            if i == 3:
                # EDA 테스트용 이미지 경계 이탈(OOB) 박스
                boxes.append((1, [620, 440, 60, 70]))

            yolo_lines = []
            for cid, (bx, by, bw, bh) in boxes:
                annotations.append(
                    {
                        "id": ann_id,
                        "image_id": i,
                        "category_id": cid,
                        "bbox": [bx, by, bw, bh],
                        "area": float(bw * bh),
                        "iscrowd": 0,
                    }
                )
                ann_id += 1
                # YOLO 정규화 중심 좌표: class_idx(0-based) cx cy w h (0~1 범위)
                cx = (bx + bw / 2.0) / w
                cy = (by + bh / 2.0) / h
                yolo_lines.append(f"{cid - 1} {cx:.6f} {cy:.6f} {bw / w:.6f} {bh / h:.6f}")
            txt_path = YOLO_DIR / f"part_{i:02d}.txt"
            txt_path.write_text("\n".join(yolo_lines) + "\n", encoding="utf-8")
        # part_04는 의도적으로 라벨 누락(EDA 진단용)

    coco = {"images": images_meta, "annotations": annotations, "categories": categories}
    (ANN_DIR / "coco_instances.json").write_text(json.dumps(coco, indent=2), encoding="utf-8")
    data_yaml = (
        f"path: {YOLO_DIR}\n"
        "train: .\n"
        "val: .\n"
        "names:\n"
        "  0: red_cap\n"
        "  1: green_cap\n"
        "  2: defect\n"
    )
    (YOLO_DIR / "data.yaml").write_text(data_yaml, encoding="utf-8")


def generate_all(seed: int = 42) -> Path:
    """모든 합성 이미지·동영상·JSON/YOLO 샘플을 data/samples/에 생성합니다."""
    rng = np.random.default_rng(seed)
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

    clean = _make_clean_part()
    lowlight = _apply_lowlight_backlight(clean)
    defective = _make_defective_part(clean)
    noisy = _make_noisy_part(clean, rng)
    tilted, corners = _make_tilted_panel()

    cv2.imwrite(str(SAMPLES_DIR / "reference_clean_part.png"), clean)
    cv2.imwrite(str(SAMPLES_DIR / "lowlight_backlit_part.png"), lowlight)
    cv2.imwrite(str(SAMPLES_DIR / "defective_part.png"), defective)
    cv2.imwrite(str(SAMPLES_DIR / "noisy_part.png"), noisy)
    cv2.imwrite(str(SAMPLES_DIR / "tilted_panel.png"), tilted)

    (SAMPLES_DIR / "panel_corners.json").write_text(
        json.dumps({"image": "tilted_panel.png", "corners_tl_tr_br_bl": corners}, indent=2),
        encoding="utf-8",
    )
    roi_templates = {
        "image": "reference_clean_part.png",
        "rois": [
            {"name": "red_cap", "xywh": [146, 126, 88, 88]},
            {"name": "green_cap", "xywh": [401, 126, 88, 88]},
            {"name": "blue_cap", "xywh": [146, 266, 88, 88]},
            {"name": "yellow_cap", "xywh": [401, 266, 88, 88]},
        ],
    }
    (SAMPLES_DIR / "roi_templates.json").write_text(
        json.dumps(roi_templates, indent=2),
        encoding="utf-8",
    )

    _make_conveyor_video(SAMPLES_DIR / "conveyor_3s.mp4", fps=15, seconds=3)
    _make_batch_and_annotations(clean, rng)
    return SAMPLES_DIR


def main() -> None:
    out = generate_all()
    print(f"Generated synthetic assets under: {out}")


if __name__ == "__main__":
    main()
