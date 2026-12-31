"""Ch04 pytest 검증."""

import importlib
import json

from shared.lecture_data import OUTPUT_DIR


def test_ch04_beginner_and_expert() -> None:
    beginner = importlib.import_module("chapters.ch05_modern_pose_hota_async_pipeline.01_beginner")
    expert = importlib.import_module("chapters.ch05_modern_pose_hota_async_pipeline.02_expert")

    b_res = beginner.run_beginner()
    assert isinstance(b_res, dict)
    assert b_res["standing_result"]["label"] == "standing"
    assert b_res["fall_result"]["label"] == "fall"

    e_res = expert.run_expert()
    assert isinstance(e_res, dict)
    assert 0.8 <= e_res["metrics"]["hota"] <= 1.0
    assert 0.8 <= e_res["metrics"]["idf1"] <= 1.0
    assert len(e_res["cross_camera_matches"]) == 3
    assert e_res["fall_events_detected"] >= 4
    assert e_res["action_counts"].get("intrusion", 0) >= 1
    parsed = json.loads(e_res["sample_event_json"])
    assert parsed["action"] == "fall"
    out_path = OUTPUT_DIR / "ch04_tracking_events.jsonl"
    assert out_path.exists()
    assert len(out_path.read_text(encoding="utf-8").strip().splitlines()) == e_res["sampled_events_count"]
