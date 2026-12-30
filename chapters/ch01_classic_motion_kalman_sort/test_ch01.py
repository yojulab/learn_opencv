"""Ch01 pytest 검증."""

import importlib


def test_ch01_beginner_and_expert() -> None:
    beginner = importlib.import_module("chapters.ch01_classic_motion_kalman_sort.01_beginner")
    expert = importlib.import_module("chapters.ch01_classic_motion_kalman_sort.02_expert")

    b_res = beginner.run_beginner()
    assert isinstance(b_res, dict)
    assert b_res["mode"] == "beginner"
    assert b_res["mean_fg_pixels"] > 50.0
    assert b_res["match_ratio"] >= 0.8

    e_res = expert.run_expert()
    assert isinstance(e_res, dict)
    assert e_res["mode"] == "expert"
    assert e_res["total_ids_created"] == 2
    assert e_res["active_tracks_end"] == 2
    assert e_res["mean_iou"] >= 0.65
    assert e_res["mean_bg_recall"] >= 0.8
