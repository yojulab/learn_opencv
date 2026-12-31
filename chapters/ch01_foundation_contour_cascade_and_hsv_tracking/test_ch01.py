"""Tests for ch01 foundation Contour, Road Lane Hough, Haar Cascade, and HSV/CamShift tracking."""

from __future__ import annotations

import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

CH_DIR = Path(__file__).resolve().parent


def _load(name: str):
    spec = spec_from_file_location(f"ch01_ocv_{name}", CH_DIR / f"{name}.py")
    assert spec and spec.loader
    mod = module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_ch01_beginner() -> None:
    res = _load("01_beginner").run_beginner()
    assert res["mode"] == "beginner"
    assert res["detected_shapes"] >= 1
    assert res["detected_faces"] >= 1
    assert res["hsv_tracked_frames"] >= 10


def test_ch01_expert() -> None:
    res = _load("02_expert").run_expert()
    assert res["mode"] == "expert"
    assert sum(res["shape_counts"].values()) >= 1
    assert res["lane_segments"] >= 1
    assert res["face_count"] >= 1
    assert res["camshift_points"] >= 10
    assert res["camshift_displacement_px"] > 5.0
    assert (CH_DIR.parent.parent / res["saved_preview"]).exists()


def test_ch01_granular_steps() -> None:
    step_files = sorted(CH_DIR.glob("step*.py"))
    assert len(step_files) == 4
    for path in step_files:
        spec = spec_from_file_location(f"ch01_ocv_{path.stem}", path)
        assert spec and spec.loader
        mod = module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        res = mod.run_step()
        assert isinstance(res, dict) and len(res) >= 3
