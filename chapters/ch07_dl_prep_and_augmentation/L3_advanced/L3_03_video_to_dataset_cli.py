"""L3-03: 비디오 → 프레임 샘플링 → CLAHE/노이즈 제거 → AlbumentationsX 증강 → 데이터셋 CLI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# AlbumentationsX(pip install albumentationsx)는 `albumentations` 네임스페이스를 유지합니다.
import albumentations as A
import cv2

# 스크립트 위치와 무관하게 저장소 루트(pyproject.toml 위치)를 sys.path에 등록합니다.
_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir, set_seed
from shared.grid_utils import make_grid_2x2
from shared.video_io import open_video_capture, read_video_meta
from shared.viewer import show_image


def enhance_frame(bgr):
    """노이즈 저감 후 LAB L채널 CLAHE 대비 개선을 수행합니다."""
    # 입력 bgr: (H, W, 3) uint8 BGR 영상 프레임
    denoised = cv2.GaussianBlur(bgr, (3, 3), 0)
    # 색상 왜곡 없이 밝기(L) 대비만 높이기 위해 LAB 색공간으로 변환합니다.
    lab = cv2.cvtColor(denoised, cv2.COLOR_BGR2LAB)
    l_ch, a_ch, b_ch = cv2.split(lab)
    # clipLimit=2.0으로 과도한 노이즈 증폭을 막고 8x8 타일 단위로 지역 대비를 보정합니다.
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l_enh = clahe.apply(l_ch)
    merged = cv2.merge([l_enh, a_ch, b_ch])
    return cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)


def main() -> None:
    parser = argparse.ArgumentParser(description="비디오 기반 학습 데이터셋 자동 생성 CLI")
    parser.add_argument("--source", type=str, default=None, help="입력 비디오 경로")
    parser.add_argument("--step", type=int, default=12, help="프레임 추출 간격")
    parser.add_argument("--aug-per-frame", type=int, default=2, help="프레임당 증강본 생성 수")
    parser.add_argument("--max-frames", type=int, default=4, help="샘플링할 최대 원본 프레임 수")
    parser.add_argument("--seed", type=int, default=42, help="난수 시드")
    # auto(X11 감지) / head(GUI 창) / headless(파일 저장 전용)
    parser.add_argument("--view-mode", choices=("auto", "head", "headless"), default=None)
    args = parser.parse_known_args()[0]

    set_seed(args.seed)
    samples_dir = ensure_samples()
    src_path = Path(args.source) if args.source else samples_dir / "conveyor_3s.mp4"
    out_dir = get_output_dir("ch07")
    # 원본 전처리 프레임(raw/)과 증강 프레임(augmented/)을 분리 저장합니다.
    ds_dir = out_dir / "L3_03_video_dataset"
    raw_dir = ds_dir / "raw"
    aug_dir = ds_dir / "augmented"
    raw_dir.mkdir(parents=True, exist_ok=True)
    aug_dir.mkdir(parents=True, exist_ok=True)

    # AlbumentationsX 2.7.7 표준 파라미터(brightness_range, contrast_range, blur_range) 사용
    augmenter = A.Compose(
        [
            A.HorizontalFlip(p=0.5),
            A.Affine(scale=(0.9, 1.1), rotate=(-12, 12), p=0.8),
            A.RandomBrightnessContrast(
                brightness_range=(-0.2, 0.2),
                contrast_range=(-0.2, 0.2),
                p=0.8,
            ),
            A.GaussianBlur(blur_range=(3, 5), p=0.3),
        ]
    )

    step = max(1, int(args.step))
    max_frames = max(1, int(args.max_frames))
    aug_per_frame = max(1, int(args.aug_per_frame))

    sampled_records = []
    preview_tiles = []
    preview_titles = []

    # 컨텍스트 매니저로 VideoCapture 리소스 누수(cap.release 누락)를 방지합니다.
    with open_video_capture(src_path) as cap:
        meta = read_video_meta(cap, source=src_path)
        idx = 0
        saved_raw = 0
        while saved_raw < max_frames:
            ret, frame = cap.read()
            if not ret:
                break
            if idx % step == 0:
                enhanced = enhance_frame(frame)
                raw_name = f"frame_{idx:03d}.png"
                raw_path = raw_dir / raw_name
                cv2.imwrite(str(raw_path), enhanced)

                aug_paths = []
                # AlbumentationsX 입력 형식(RGB, (H, W, 3), uint8)으로 변환
                rgb = cv2.cvtColor(enhanced, cv2.COLOR_BGR2RGB)
                for a_idx in range(aug_per_frame):
                    aug_rgb = augmenter(image=rgb)["image"]
                    aug_bgr = cv2.cvtColor(aug_rgb, cv2.COLOR_RGB2BGR)
                    aug_name = f"frame_{idx:03d}_aug{a_idx + 1}.png"
                    aug_path = aug_dir / aug_name
                    cv2.imwrite(str(aug_path), aug_bgr)
                    aug_paths.append(str(aug_path))

                    # 요약 2x2 그리드용으로 첫 프레임의 원본/보정본/증강본 최대 4장을 수집합니다.
                    if len(preview_tiles) < 4:
                        if a_idx == 0 and saved_raw == 0:
                            preview_tiles.append(frame)
                            preview_titles.append(f"원본 F:{idx:02d}")
                            preview_tiles.append(enhanced)
                            preview_titles.append(f"CLAHE+Denoise F:{idx:02d}")
                        if len(preview_tiles) < 4:
                            preview_tiles.append(aug_bgr)
                            preview_titles.append(f"증강 F:{idx:02d} #{a_idx + 1}")

                sampled_records.append(
                    {
                        "frame_index": idx,
                        "timestamp_sec": round(idx / meta.fps, 3),
                        "raw_path": str(raw_path),
                        "augmented_paths": aug_paths,
                    }
                )
                saved_raw += 1
            idx += 1

    grid = make_grid_2x2(preview_tiles, titles=preview_titles, tile_size=(360, 240))
    summary_png = show_image(
        "ch07_L3_03_video_dataset_summary",
        grid,
        save_path=out_dir / "L3_03_dataset_summary.png",
        view_mode=args.view_mode,
    )
    # 데이터셋 요약 JSON: 원본 비디오 FPS, AlbumentationsX 버전, 추출·증강 장수 및 파일 목록
    summary = {
        "source_video": str(src_path),
        "video_fps": meta.fps,
        "albumentations_version": A.__version__,
        "sampled_frames": len(sampled_records),
        "total_augmented": len(sampled_records) * aug_per_frame,
        "dataset_dir": str(ds_dir),
        "summary_png": str(summary_png),
        "records": sampled_records,
    }
    summary_json = out_dir / "L3_03_dataset_summary.json"
    summary_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print(
        f"[L3-03] 데이터셋 내보내기 완료: 원본 {len(sampled_records)}장, "
        f"증강 {summary['total_augmented']}장 -> {ds_dir}"
    )
    print(f"[L3-03] 요약 JSON: {summary_json}, 요약 PNG: {summary_png}")


if __name__ == "__main__":
    main()
