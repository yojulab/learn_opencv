"""Ch02 pytest 검증."""

import importlib
import importlib.util
import sys
from pathlib import Path

from shared.lecture_data import OUTPUT_DIR

CH_DIR = Path(__file__).resolve().parent


def test_ch02_beginner_and_expert() -> None:
    beginner = importlib.import_module("chapters.ch06_classic_appearance_roi_mota.01_beginner")
    expert = importlib.import_module("chapters.ch06_classic_appearance_roi_mota.02_expert")

    b_res = beginner.run_beginner()
    assert isinstance(b_res, dict)
    assert b_res["sim_same_color"] > b_res["sim_diff_color"]
    assert b_res["line_cross_count"] >= 2

    e_res = expert.run_expert()
    assert isinstance(e_res, dict)
    assert e_res["bhattacharyya_same"] > e_res["bhattacharyya_other"]
    assert e_res["in_gate_accepted"] is True
    assert e_res["out_gate_rejected"] is True
    assert e_res["line_in_count"] + e_res["line_out_count"] >= 2
    assert e_res["roi_intrusions"] >= 2
    assert e_res["idsw"] >= 1
    assert e_res["fragmentations"] >= 1
    assert e_res["multithread"]["processed_frames"] == 30
    assert 0.5 <= e_res["mota"] <= 1.0
    assert (OUTPUT_DIR / "ch02_tracks_roi.png").exists()


def test_ch03_granular_steps() -> None:
    step_files = sorted(CH_DIR.glob("step*.py"))
    assert len(step_files) == 4
    for path in step_files:
        spec = importlib.util.spec_from_file_location(f"test_{CH_DIR.name}_{path.stem}", path)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        res = mod.run_step()
        assert isinstance(res, dict) and len(res) >= 3

