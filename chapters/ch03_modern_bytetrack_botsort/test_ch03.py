"""Ch03 pytest 검증."""

import importlib


def test_ch03_beginner_and_expert() -> None:
    beginner = importlib.import_module("chapters.ch03_modern_bytetrack_botsort.01_beginner")
    expert = importlib.import_module("chapters.ch03_modern_bytetrack_botsort.02_expert")

    b_res = beginner.run_beginner()
    assert isinstance(b_res, dict)
    assert b_res["matched_stage1"] == [1]
    assert b_res["recovered_stage2"] == [2]
    assert b_res["remaining_unmatched"] == 0

    e_res = expert.run_expert()
    assert isinstance(e_res, dict)
    assert e_res["mean_iou_with_cmc"] > e_res["mean_iou_no_cmc"]
    assert e_res["stage1_matched"] == 2
    assert e_res["stage2_recovered"] == 2
    assert e_res["recovery_rate"] == 1.0
