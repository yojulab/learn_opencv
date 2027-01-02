"""Ch01 pytest 검증."""

import importlib

from shared.lecture_data import OUTPUT_DIR


def test_ch01_beginner_and_expert() -> None:
    beginner = importlib.import_module("chapters.ch05_classic_motion_kalman_sort.01_beginner")
    expert = importlib.import_module("chapters.ch05_classic_motion_kalman_sort.02_expert")

    b_res = beginner.run_beginner()
    assert isinstance(b_res, dict)
    assert b_res["mode"] == "beginner"
    assert b_res["num_frames"] == 30
    assert b_res["mean_fg_pixels"] > 100.0
    assert b_res["match_ratio"] >= 0.8

    e_res = expert.run_expert()
    assert isinstance(e_res, dict)
    assert e_res["mode"] == "expert"
    assert e_res["total_ids_created"] >= 3
    assert e_res["active_tracks_end"] >= 2
    assert e_res["mean_iou"] >= 0.55
    assert e_res["mean_bg_recall"] >= 0.75
    assert (OUTPUT_DIR / "ch01_sort_report.json").exists()


def test_ch02_granular_steps() -> None:
    import sys
    from importlib.util import module_from_spec, spec_from_file_location
    from pathlib import Path

    CH_DIR = Path(__file__).resolve().parent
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
