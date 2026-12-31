"""Tests for ch02 beginner-mid contrast/histogram, thresholding, affine/perspective warp, and stereo/QR."""

from __future__ import annotations

import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

CH_DIR = Path(__file__).resolve().parent


def _load(name: str):
    spec = spec_from_file_location(f"ch02_ocv_{name}", CH_DIR / f"{name}.py")
    assert spec and spec.loader
    mod = module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_ch02_beginner() -> None:
    res = _load("01_beginner").run_beginner()
    assert res["mode"] == "beginner"
    assert 0 < res["otsu_threshold_sudoku"] < 255
    assert 0.0 < res["sudoku_adapt_white_ratio"] < 1.0
    assert res["disparity_mean"] >= 0.0
    assert res["visual_output"]
    assert (CH_DIR.parent.parent / res["visual_output"]).exists()


def test_ch02_expert() -> None:
    res = _load("02_expert").run_expert()
    assert res["mode"] == "expert"
    assert res["warped_shape"] == [420, 320, 3]
    assert res["disparity_mean"] >= 0.0
    assert res["qr_detected"] is True
    assert res["visual_output"]
    assert (CH_DIR.parent.parent / res["visual_output"]).exists()


def test_ch02_granular_steps() -> None:
    step_files = sorted(CH_DIR.glob("step*.py"))
    assert len(step_files) == 4
    for path in step_files:
        spec = spec_from_file_location(f"ch02_ocv_{path.stem}", path)
        assert spec and spec.loader
        mod = module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        res = mod.run_step()
        assert isinstance(res, dict) and len(res) >= 3
        assert "visual_output" in res and res["visual_output"]
        assert (CH_DIR.parent.parent / res["visual_output"]).exists()
