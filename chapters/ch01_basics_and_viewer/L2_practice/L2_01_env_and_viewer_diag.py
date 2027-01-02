"""L2_01. OpenCV 실행 환경 진단기 및 통합 뷰어 데모 CLI.

opencv-python / opencv-python-headless 충돌 여부, HighGUI 백엔드,
DISPLAY 환경변수를 점검해 JSON 리포트와 시각 카드 이미지를 저장합니다.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import get_output_dir
from shared.grid_utils import draw_korean_text
from shared.viewer import diagnose_opencv_env, resolve_view_mode, show_image


def build_diag_card(report: dict[str, object], effective_mode: str) -> np.ndarray:
    canvas = np.full((340, 720, 3), 24, dtype=np.uint8)
    lines = [
        f"OpenCV 환경 진단 리포트 (v{report['cv2_version']})",
        f"설치 패키지: {report['installed']}",
        f"패키지 충돌: {report['conflict']} | HighGUI: {report['has_highgui']}",
        f"DISPLAY: {report['display_env'] or '(비어 있음)'} | GUI 가능: {report['can_show_gui']}",
        f"실제 뷰 모드: {effective_mode}",
    ]
    y = 32
    for idx, text in enumerate(lines):
        color = (120, 240, 150) if idx == 0 else (235, 240, 248)
        canvas = draw_korean_text(
            canvas,
            text,
            pos=(24, y),
            font_size=18 if idx == 0 else 15,
            color_bgr=color,
            bg_bgr=(35, 44, 62),
        )
        y += 54
    if report["warning"]:
        canvas = draw_korean_text(
            canvas,
            f"경고: {report['warning']}",
            pos=(24, y),
            font_size=14,
            color_bgr=(120, 170, 255),
            bg_bgr=(60, 28, 28),
        )
    return canvas


def main() -> None:
    parser = argparse.ArgumentParser(description="OpenCV 환경 진단 및 통합 뷰어 데모")
    parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
    parser.add_argument("--out-json", type=Path, default=None)
    args = parser.parse_known_args()[0]

    out_dir = get_output_dir("ch01")
    report = diagnose_opencv_env()
    effective_mode = resolve_view_mode(args.view_mode)
    report["requested_view_mode"] = args.view_mode or "auto"
    report["effective_view_mode"] = effective_mode

    json_path = args.out_json or (out_dir / "L2_01_env_diag.json")
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    card = build_diag_card(report, effective_mode)
    img_path = show_image(
        "ch01_l2_01_env_diag",
        card,
        save_path=out_dir / "L2_01_env_diag.png",
        view_mode=args.view_mode,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"JSON saved: {json_path}")
    print(f"Card saved: {img_path}")


if __name__ == "__main__":
    main()
