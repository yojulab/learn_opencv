"""Ch03 pytest 검증."""

import importlib

from shared.lecture_data import OUTPUT_DIR


def test_ch03_beginner_and_expert() -> None:
    beginner = importlib.import_module("chapters.ch03_modern_bytetrack_botsort.01_beginner")
    expert = importlib.import_module("chapters.ch03_modern_bytetrack_botsort.02_expert")

    b_res = beginner.run_beginner()
    assert isinstance(b_res, dict)
    assert len(b_res["matched_stage1"]) == 2
    assert b_res["recovered_stage2"] == [2]
    assert b_res["remaining_unmatched"] == 0

    e_res = expert.run_expert()
    assert isinstance(e_res, dict)
    assert e_res["mean_iou_with_cmc"] > e_res["mean_iou_no_cmc"]
    comp = e_res["comparison"]
    assert set(comp.keys()) == {"sort", "bytetrack", "botsort", "ocsort"}
    assert comp["bytetrack"]["mota"] >= comp["sort"]["mota"]
    assert comp["botsort"]["mota"] >= comp["sort"]["mota"]
    assert comp["bytetrack"]["stage2_recoveries"] >= 1
    assert (OUTPUT_DIR / "ch03_mot_comparison.json").exists()
