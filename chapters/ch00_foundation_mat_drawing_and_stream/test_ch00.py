"""Tests for ch00 foundation OpenCV Mat, drawing, bitwise compositing, and video stream."""

from __future__ import annotations

import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

CH_DIR = Path(__file__).resolve().parent


def _load(name: str):
    spec = spec_from_file_location(f"ch00_ocv_{name}", CH_DIR / f"{name}.py")
    assert spec and spec.loader
    mod = module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_ch00_beginner() -> None:
    res = _load("01_beginner").run_beginner()
    assert res["mode"] == "beginner"
    assert res["bitwise_pixels"]["or"] >= res["bitwise_pixels"]["xor"]
    assert res["bitwise_pixels"]["or"] >= res["bitwise_pixels"]["and"]
    assert res["video_stream"]["sampled_frames"] >= 1


def test_ch00_expert() -> None:
    res = _load("02_expert").run_expert()
    assert res["mode"] == "expert"
    assert res["interp_nn_vs_linear_mae"] >= 0.0
    assert 0.0 < res["logo_mask_coverage"] < 1.0
    assert res["video_props"]["frame_count"] >= 1
    assert (CH_DIR.parent.parent / res["saved_preview"]).exists()


def test_ch00_granular_steps() -> None:
    step_files = sorted(CH_DIR.glob("step*.py"))
    assert len(step_files) == 4
    for path in step_files:
        spec = spec_from_file_location(f"ch00_ocv_{path.stem}", path)
        assert spec and spec.loader
        mod = module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        res = mod.run_step()
        assert isinstance(res, dict) and len(res) >= 3
