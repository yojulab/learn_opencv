"""Ch04 pytest 검증."""

import importlib
import json


def test_ch04_beginner_and_expert() -> None:
    beginner = importlib.import_module("chapters.ch04_modern_pose_hota_async_pipeline.01_beginner")
    expert = importlib.import_module("chapters.ch04_modern_pose_hota_async_pipeline.02_expert")

    b_res = beginner.run_beginner()
    assert isinstance(b_res, dict)
    assert b_res["standing_result"]["label"] == "standing"
    assert b_res["fall_result"]["label"] == "fall"

    e_res = expert.run_expert()
    assert isinstance(e_res, dict)
    assert 0.8 <= e_res["metrics"]["hota"] <= 1.0
    assert 0.8 <= e_res["metrics"]["idf1"] <= 1.0
    assert len(e_res["cross_camera_matches"]) == 2
    assert e_res["fall_events_detected"] >= 1
    parsed = json.loads(e_res["sample_event_json"])
    assert parsed["action"] == "fall"
