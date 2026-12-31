"""Ch04 pytest 검증."""

import importlib
import importlib.util
import json
import sys
from pathlib import Path

from shared.lecture_data import OUTPUT_DIR

CH_DIR = Path(__file__).resolve().parent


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


def test_ch05_granular_steps() -> None:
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

