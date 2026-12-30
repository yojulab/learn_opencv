"""환경 변수 자동 로드, 결정론적 시드 고정 및 성능 리포트 유틸리티."""

from __future__ import annotations

import json
import os
import random
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import numpy as np
from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_project_env(env_path: Path | None = None) -> None:
    """저장소 루트의 .env 파일을 안전하게 로드합니다."""
    target = env_path or (REPO_ROOT / ".env")
    if target.exists():
        load_dotenv(dotenv_path=target, override=False)


load_project_env()


def is_offline_mode() -> bool:
    """오프라인 폴백 모드 여부를 반환합니다."""
    val = os.getenv("LECTURE_OFFLINE_FALLBACK", "true").strip().lower()
    return val in {"1", "true", "yes", "on"}


def seed_everything(seed: int | None = None) -> int:
    """Python random 및 NumPy 난수 시드를 고정합니다."""
    if seed is None:
        seed = int(os.getenv("RANDOM_SEED", "42"))
    random.seed(seed)
    np.random.seed(seed)
    return seed


@contextmanager
def measure_latency(label: str = "operation") -> Iterator[dict[str, Any]]:
    """코드 블록의 실행 시간(ms)을 측정합니다."""
    stats: dict[str, Any] = {"label": label, "elapsed_ms": 0.0}
    start = time.perf_counter()
    try:
        yield stats
    finally:
        stats["elapsed_ms"] = round((time.perf_counter() - start) * 1000.0, 3)


def print_report(title: str, metrics: dict[str, Any]) -> None:
    """정량 지표 딕셔너리를 읽기 쉬운 JSON 형식으로 출력합니다."""
    print(f"\n=== {title} ===")
    print(json.dumps(metrics, ensure_ascii=False, indent=2, default=str))
