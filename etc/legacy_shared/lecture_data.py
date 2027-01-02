"""learn_opencv 강의 실습용 결정론적(seed=42) 오프라인 데이터셋 생성 및 로더.

실행:
    python -m shared.lecture_data
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
OUTPUT_DIR = DATA_DIR / "outputs"
IMAGES_DIR = DATA_DIR / "images"
VIDEOS_DIR = DATA_DIR / "videos"
HAAR_DIR = DATA_DIR / "haar_cascades"
SEQUENCES_DIR = DATA_DIR / "sequences"
POSES_DIR = DATA_DIR / "poses"

CONVEYOR_FRAMES_PATH = SEQUENCES_DIR / "conveyor_mot_frames.npz"
MOT_JSON_PATH = SEQUENCES_DIR / "mot_detections_and_gt.json"
POSES_JSON_PATH = POSES_DIR / "worker_keypoints_seq.json"

COCO_17_KEYPOINTS = [
    "nose",
    "left_eye",
    "right_eye",
    "left_ear",
    "right_ear",
    "left_shoulder",
    "right_shoulder",
    "left_elbow",
    "right_elbow",
    "left_wrist",
    "right_wrist",
    "left_hip",
    "right_hip",
    "left_knee",
    "right_knee",
    "left_ankle",
    "right_ankle",
]


def _l2_norm(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-8 else v


def _generate_conveyor_sequence(seed: int = 42) -> tuple[dict[str, np.ndarray], dict[str, Any]]:
    rng = np.random.default_rng(seed)
    num_frames = 30
    size = 96
    box_w, box_h = 14, 14

    # Nominal object RGB colors (Red, Green, Blue)
    obj_colors = np.array(
        [
            [225, 55, 50],
            [50, 195, 75],
            [45, 95, 225],
        ],
        dtype=np.uint8,
    )
    base_embs = np.stack([_l2_norm(rng.normal(0.0, 1.0, 16).astype(np.float32)) for _ in range(3)], axis=0)

    # Smooth conveyor background with slight horizontal stripe texture for optical flow
    yy, xx = np.mgrid[0:size, 0:size]
    bg_gray = (38.0 + 4.0 * np.sin(xx * 0.25) + 2.0 * np.cos(yy * 0.25)).astype(np.float32)
    bg_rgb = np.stack([bg_gray, bg_gray, bg_gray], axis=-1)

    # Camera jitter: small vibration plus sharp pans at t=10 and t=21 to test CMC
    jitter_xy = np.zeros((num_frames, 2), dtype=np.float32)
    for t in range(1, num_frames):
        if t == 10:
            jitter_xy[t] = np.array([14.0, -6.0], dtype=np.float32)
        elif t == 21:
            jitter_xy[t] = np.array([-12.0, 7.0], dtype=np.float32)
        else:
            jitter_xy[t] = rng.normal(0.0, 0.7, 2).astype(np.float32)

    cum_shift = np.cumsum(jitter_xy, axis=0)
    frames = np.zeros((num_frames, size, size, 3), dtype=np.uint8)
    affine_cmc = np.zeros((num_frames, 2, 3), dtype=np.float32)
    json_frames: list[dict[str, Any]] = []

    virtual_line = [[0.0, 48.0], [96.0, 48.0]]
    roi_polygon = [[24.0, 24.0], [72.0, 24.0], [72.0, 72.0], [24.0, 72.0]]

    # Initial world-frame top-left coordinates & velocities (chosen to cross y=48 and enter ROI)
    starts = np.array([[10.0, 12.0], [42.0, 74.0], [74.0, 22.0]], dtype=np.float32)
    vels = np.array([[2.1, 1.9], [0.2, -2.0], [-1.7, 1.4]], dtype=np.float32)

    for t in range(num_frames):
        dx, dy = float(0.35 * jitter_xy[t, 0]), float(0.35 * jitter_xy[t, 1])
        aff = np.array([[1.0, 0.0, dx], [0.0, 1.0, dy]], dtype=np.float32)
        affine_cmc[t] = aff

        frame_f = bg_rgb + rng.normal(0.0, 1.2, (size, size, 3)).astype(np.float32)
        gt_tracks: list[dict[str, Any]] = []
        detections: list[dict[str, Any]] = []

        for idx in range(3):
            tid = idx + 1
            # World coordinates shifted by cumulative camera pan/jitter (clamped to keep visible)
            world_tl = starts[idx] + vels[idx] * t
            img_tl = world_tl + 0.35 * cum_shift[t]
            x1 = float(np.clip(img_tl[0], 2.0, size - box_w - 2.0))
            y1 = float(np.clip(img_tl[1], 2.0, size - box_h - 2.0))
            x2, y2 = x1 + box_w, y1 + box_h
            cx, cy = 0.5 * (x1 + x2), 0.5 * (y1 + y2)

            # Occlusion window: track 2 at t in [12, 15], track 3 at t in [20, 22]
            occluded = (tid == 2 and 12 <= t <= 15) or (tid == 3 and 20 <= t <= 22)

            ix1, iy1, ix2, iy2 = int(round(x1)), int(round(y1)), int(round(x2)), int(round(y2))
            color = obj_colors[idx].astype(np.float32)
            if occluded:
                # Dim partial occlusion patch
                frame_f[iy1:iy2, ix1:ix2] = 0.55 * frame_f[iy1:iy2, ix1:ix2] + 0.45 * color
            else:
                frame_f[iy1:iy2, ix1:ix2] = color + rng.normal(0.0, 4.0, (iy2 - iy1, ix2 - ix1, 3))

            gt_box = [round(x1, 3), round(y1, 3), round(x2, 3), round(y2, 3)]
            gt_tracks.append(
                {
                    "track_id": tid,
                    "box": gt_box,
                    "center": [round(cx, 3), round(cy, 3)],
                    "embedding": [round(float(v), 5) for v in base_embs[idx]],
                    "color_rgb": [int(c) for c in obj_colors[idx]],
                    "occluded": bool(occluded),
                }
            )

            # Detection with realistic noise & occlusion confidence drop
            det_noise = rng.normal(0.0, 0.7 if not occluded else 1.4, 4)
            det_box = [
                round(float(np.clip(x1 + det_noise[0], 0.0, size - 2.0)), 3),
                round(float(np.clip(y1 + det_noise[1], 0.0, size - 2.0)), 3),
                round(float(np.clip(x2 + det_noise[2], 2.0, size)), 3),
                round(float(np.clip(y2 + det_noise[3], 2.0, size)), 3),
            ]
            det_emb = _l2_norm(base_embs[idx] + rng.normal(0.0, 0.06 if not occluded else 0.14, 16).astype(np.float32))
            conf = float(rng.uniform(0.24, 0.39)) if occluded else float(rng.uniform(0.76, 0.96))

            # Track 2 completely missed at t=14 to create a classic fragmentation/IDSW case for naive trackers
            if not (tid == 2 and t == 14):
                detections.append(
                    {
                        "box": det_box,
                        "conf": round(conf, 4),
                        "embedding": [round(float(v), 5) for v in det_emb],
                        "color_rgb": [int(c) for c in obj_colors[idx]],
                        "occluded": bool(occluded),
                        "gt_id": tid,
                    }
                )

        # Occasional low-conf false positive clutter detection
        if t in {7, 17, 24}:
            fp_emb = _l2_norm(rng.normal(0.0, 1.0, 16).astype(np.float32))
            detections.append(
                {
                    "box": [4.0, 76.0, 16.0, 88.0],
                    "conf": 0.18,
                    "embedding": [round(float(v), 5) for v in fp_emb],
                    "color_rgb": [128, 128, 128],
                    "occluded": False,
                    "gt_id": -1,
                }
            )

        frames[t] = np.clip(frame_f, 0.0, 255.0).astype(np.uint8)
        json_frames.append(
            {
                "frame_idx": t,
                "jitter_xy": [round(dx, 4), round(dy, 4)],
                "affine_2x3": [[round(float(v), 5) for v in row] for row in aff],
                "gt_tracks": gt_tracks,
                "detections": detections,
            }
        )

    npz_payload = {
        "frames": frames,
        "bg_gray": bg_gray,
        "jitter_xy": jitter_xy,
        "affine_cmc": affine_cmc,
        "object_colors_rgb": obj_colors,
        "seed": np.array([seed], dtype=np.int32),
    }
    json_payload = {
        "seed": seed,
        "num_frames": num_frames,
        "frame_size": size,
        "virtual_line": virtual_line,
        "roi_polygon": roi_polygon,
        "frames": json_frames,
    }
    return npz_payload, json_payload


def _build_pose_keypoints(cx: float, cy: float, pose: str, phase: float) -> list[list[float]]:
    """17 COCO keypoints [x, y, conf] for standing/walk/intrusion/fall."""
    sway = 2.0 * np.sin(phase)
    if pose == "fall":
        # Horizontal body posture
        pts = [
            (cx - 26, cy - 2), (cx - 24, cy - 4), (cx - 24, cy), (cx - 20, cy - 5), (cx - 20, cy + 1),
            (cx - 12, cy - 4), (cx - 12, cy + 4),
            (cx - 2, cy - 7), (cx - 2, cy + 7),
            (cx + 6, cy - 6), (cx + 6, cy + 6),
            (cx + 10, cy - 3), (cx + 10, cy + 3),
            (cx + 22, cy - 4), (cx + 22, cy + 4),
            (cx + 32, cy - 3), (cx + 32, cy + 3),
        ]
    else:
        # Vertical standing / walking posture
        leg = 4.0 * np.sin(phase) if pose in {"walk", "intrusion"} else 0.0
        pts = [
            (cx, cy - 28), (cx - 2, cy - 30), (cx + 2, cy - 30), (cx - 4, cy - 28), (cx + 4, cy - 28),
            (cx - 7, cy - 18), (cx + 7, cy - 18),
            (cx - 10, cy - 8 + sway * 0.5), (cx + 10, cy - 8 - sway * 0.5),
            (cx - 11, cy + 2 + sway), (cx + 11, cy + 2 - sway),
            (cx - 5, cy + 2), (cx + 5, cy + 2),
            (cx - 6 + leg * 0.5, cy + 15), (cx + 6 - leg * 0.5, cy + 15),
            (cx - 6 + leg, cy + 28), (cx + 6 - leg, cy + 28),
        ]
    return [[round(float(x), 2), round(float(y), 2), 0.95] for x, y in pts]


def _generate_worker_keypoints(seed: int = 42) -> dict[str, Any]:
    rng = np.random.default_rng(seed + 100)
    num_frames = 24
    fps = 10.0
    restricted_zone = [[42.0, 20.0], [88.0, 20.0], [88.0, 82.0], [42.0, 82.0]]

    sequence: list[dict[str, Any]] = []
    gt_id_frames: list[dict[str, int]] = []
    pred_id_frames: list[dict[str, int]] = []

    for idx in range(num_frames):
        ts = round(idx / fps, 2)
        if idx < 10:
            action = "walk"
            cx, cy = 22.0 + idx * 1.8, 52.0
            box = [cx - 10, cy - 32, cx + 10, cy + 32]
            tilt_deg = float(6.0 + rng.uniform(0.0, 5.0))
            drop_vel = float(0.8 + rng.uniform(0.0, 1.2))
        elif idx < 16:
            action = "intrusion"
            cx, cy = 46.0 + (idx - 10) * 2.5, 52.0
            box = [cx - 11, cy - 32, cx + 11, cy + 32]
            tilt_deg = float(10.0 + rng.uniform(0.0, 6.0))
            drop_vel = float(1.5 + rng.uniform(0.0, 1.5))
        else:
            action = "fall"
            cx, cy = 62.0, 66.0
            box = [cx - 32, cy - 10, cx + 32, cy + 10]
            tilt_deg = float(74.0 + rng.uniform(0.0, 8.0))
            drop_vel = float(20.0 + rng.uniform(0.0, 5.0))

        w = box[2] - box[0]
        h = box[3] - box[1]
        kps = _build_pose_keypoints(cx, cy, action, phase=idx * 0.7)
        sequence.append(
            {
                "frame_idx": idx,
                "timestamp_sec": ts,
                "global_id": 101,
                "action_gt": action,
                "box": [round(float(v), 2) for v in box],
                "aspect_ratio": round(float(w / max(1e-6, h)), 3),
                "torso_tilt_deg": round(tilt_deg, 2),
                "drop_velocity": round(drop_vel, 2),
                "keypoints": kps,
            }
        )

        # HOTA/IDF1 sample frame logs (2 workers, 1 brief miss at t=14)
        gt_id_frames.append({"0": 1, "1": 2})
        if idx == 14:
            pred_id_frames.append({"0": 10})
        else:
            pred_id_frames.append({"0": 10, "1": 20})

    embs = [_l2_norm(rng.normal(0.0, 1.0, 16).astype(np.float32)) for _ in range(3)]
    cam_a_log = [
        {"id": "A1", "ts": 1.00, "embedding": [round(float(v), 5) for v in embs[0]]},
        {"id": "A2", "ts": 1.12, "embedding": [round(float(v), 5) for v in embs[1]]},
        {"id": "A3", "ts": 1.25, "embedding": [round(float(v), 5) for v in embs[2]]},
    ]
    cam_b_log = [
        {"id": "B9", "ts": 1.08, "embedding": [round(float(v), 5) for v in _l2_norm(embs[0] + rng.normal(0.0, 0.05, 16))]},
        {"id": "B4", "ts": 1.20, "embedding": [round(float(v), 5) for v in _l2_norm(embs[1] + rng.normal(0.0, 0.05, 16))]},
        {"id": "B7", "ts": 1.35, "embedding": [round(float(v), 5) for v in _l2_norm(embs[2] + rng.normal(0.0, 0.05, 16))]},
        {"id": "B_stale", "ts": 3.50, "embedding": [round(float(v), 5) for v in embs[0]]},
    ]

    return {
        "seed": seed,
        "num_frames": num_frames,
        "fps": fps,
        "keypoint_names": COCO_17_KEYPOINTS,
        "restricted_zone": restricted_zone,
        "sequence": sequence,
        "gt_id_frames": gt_id_frames,
        "pred_id_frames": pred_id_frames,
        "cam_a_log": cam_a_log,
        "cam_b_log": cam_b_log,
    }


def ensure_lecture_data(force: bool = False, seed: int = 42) -> dict[str, Path]:
    """data/ 디렉터리에 결정론적 강의 실습 자산을 생성(또는 확인)합니다."""
    SEQUENCES_DIR.mkdir(parents=True, exist_ok=True)
    POSES_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if force or not CONVEYOR_FRAMES_PATH.exists() or not MOT_JSON_PATH.exists():
        npz_payload, json_payload = _generate_conveyor_sequence(seed=seed)
        np.savez_compressed(CONVEYOR_FRAMES_PATH, **npz_payload)
        MOT_JSON_PATH.write_text(json.dumps(json_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    if force or not POSES_JSON_PATH.exists():
        pose_payload = _generate_worker_keypoints(seed=seed)
        POSES_JSON_PATH.write_text(json.dumps(pose_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "conveyor_mot_frames": CONVEYOR_FRAMES_PATH,
        "mot_detections_and_gt": MOT_JSON_PATH,
        "worker_keypoints_seq": POSES_JSON_PATH,
    }


def load_conveyor_mot_frames() -> dict[str, np.ndarray]:
    """conveyor_mot_frames.npz 데이터를 로드합니다."""
    ensure_lecture_data()
    with np.load(CONVEYOR_FRAMES_PATH) as data:
        return {k: data[k] for k in data.files}


def load_mot_detections_and_gt() -> dict[str, Any]:
    """mot_detections_and_gt.json 데이터를 로드합니다."""
    ensure_lecture_data()
    return json.loads(MOT_JSON_PATH.read_text(encoding="utf-8"))


def load_worker_keypoints_seq() -> dict[str, Any]:
    """worker_keypoints_seq.json 데이터를 로드합니다."""
    ensure_lecture_data()
    return json.loads(POSES_JSON_PATH.read_text(encoding="utf-8"))


def load_sample_image(filename: str, as_bgr: bool = False) -> np.ndarray:
    """data/images/ 내 실습 이미지를 RGB(기본) 또는 BGR uint8 배열로 로드합니다."""
    path = IMAGES_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Sample image not found: {path}")
    rgb = np.asarray(Image.open(path).convert("RGB"), dtype=np.uint8)
    return rgb[..., ::-1].copy() if as_bgr else rgb


def inspect_video_stream(filename: str = "roadway_01.mp4", sample_count: int = 3) -> dict[str, Any]:
    """data/videos/ 비디오 파일의 속성(FPS, 프레임 수, 해상도)과 대표 프레임을 추출합니다.

    OpenCV(cv2.VideoCapture)가 설치되어 있으면 실제 디코딩을 수행하고,
    최소 오프라인 환경에서는 파일 크기 및 합성 대체 프레임을 반환합니다.
    """
    path = VIDEOS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Sample video not found: {path}")
    size_bytes = path.stat().st_size

    try:
        import cv2  # type: ignore[import-not-found]
    except ImportError:
        cv2 = None

    if cv2 is not None:
        cap = cv2.VideoCapture(str(path))
        if cap.isOpened():
            fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
            frames: list[np.ndarray] = []
            step = max(1, frame_count // max(1, sample_count))
            for idx in range(0, max(1, frame_count), step):
                if len(frames) >= sample_count:
                    break
                cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
                ok, frame_bgr = cap.read()
                if ok and frame_bgr is not None:
                    frames.append(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB))
            cap.release()
            if frames:
                return {
                    "backend": f"opencv-{cv2.__version__}",
                    "path": f"data/videos/{filename}",
                    "size_bytes": size_bytes,
                    "fps": round(fps, 2),
                    "frame_count": frame_count,
                    "width": width,
                    "height": height,
                    "frames_rgb": frames,
                }

    # Minimal offline fallback when cv2 is not installed
    seq = load_conveyor_mot_frames()["frames"]
    indices = np.linspace(0, len(seq) - 1, num=max(1, sample_count), dtype=int)
    return {
        "backend": "fallback-metadata-and-seq",
        "path": f"data/videos/{filename}",
        "size_bytes": size_bytes,
        "fps": 30.0,
        "frame_count": int(len(seq)),
        "width": int(seq.shape[2]),
        "height": int(seq.shape[1]),
        "frames_rgb": [seq[i] for i in indices],
    }


def main() -> None:
    paths = ensure_lecture_data(force=True, seed=42)
    summary = {k: {"path": str(v.relative_to(REPO_ROOT)), "bytes": v.stat().st_size} for k, v in paths.items()}
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
