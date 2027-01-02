"""learn_opencv 전역 경로, 뷰 모드 설정 및 샘플 데이터 자동 준비 유틸리티."""

from __future__ import annotations

import os
import random
import subprocess
import sys
from pathlib import Path

import numpy as np


def resolve_repo_root(start: Path | None = None) -> Path:
    """스크립트와 Jupyter 노트북(`__file__` 부재) 환경 모두에서 저장소 루트를 탐색합니다."""
    # 시작 경로와 현재 작업 디렉터리(cwd)를 모두 후보에 넣어 실행 위치 의존성을 없앱니다.
    candidates: list[Path] = []
    if start is not None:
        candidates.append(start.resolve())
    candidates.append(Path.cwd().resolve())
    # 상위 폴더로 거슬러 올라가며 pyproject.toml + shared/ 폴더가 함께 있는 위치를 찾습니다.
    for base in candidates:
        for parent in (base, *base.parents):
            if (parent / "pyproject.toml").exists() and (parent / "shared").is_dir():
                return parent
    # 탐색 실패 시 shared/config.py의 부모의 부모 디렉터리를 기본 루트로 사용합니다.
    return Path(__file__).resolve().parents[1]


# 프로젝트 전역 디렉터리 상수 (OS 독립적인 pathlib.Path 사용)
REPO_ROOT = resolve_repo_root(Path(__file__))
DATA_DIR = REPO_ROOT / "data"
SAMPLES_DIR = DATA_DIR / "samples"
ANNOTATIONS_DIR = SAMPLES_DIR / "annotations"
BATCH_PARTS_DIR = SAMPLES_DIR / "batch_parts"
OUTPUT_DIR = REPO_ROOT / "outputs"

# 환경 변수로 기본 뷰어 모드(auto/head/headless)와 창 대기 시간(ms)을 제어합니다.
DEFAULT_VIEW_MODE = (
    os.getenv("VIEW_MODE", os.getenv("LECTURE_VISUAL_MODE", "auto")).strip().lower()
)
DEFAULT_WAIT_KEY_MS = int(os.getenv("WAIT_KEY_MS", os.getenv("LECTURE_WAITKEY_MS", "500")))


def set_seed(seed: int = 42) -> int:
    """Python/NumPy 난수 시드를 고정해 실습 실행 결과를 항상 재현 가능하게 합니다."""
    random.seed(seed)
    np.random.seed(seed)
    return seed


def get_output_dir(subdir: str = "") -> Path:
    """산출물 디렉터리(`outputs/<subdir>`)가 없으면 생성하고 경로를 반환합니다."""
    target = OUTPUT_DIR / subdir if subdir else OUTPUT_DIR
    # parents=True, exist_ok=True: 중간 폴더가 없거나 이미 있어도 안전하게 통과합니다.
    target.mkdir(parents=True, exist_ok=True)
    return target


def ensure_samples() -> Path:
    """필수 합성 샘플 파일이 없으면 generate_synthetic_assets.py를 자동 실행합니다."""
    required = [
        SAMPLES_DIR / "lowlight_backlit_part.png",
        SAMPLES_DIR / "tilted_panel.png",
        SAMPLES_DIR / "noisy_part.png",
        SAMPLES_DIR / "reference_clean_part.png",
        SAMPLES_DIR / "defective_part.png",
        SAMPLES_DIR / "conveyor_3s.mp4",
        SAMPLES_DIR / "panel_corners.json",
        SAMPLES_DIR / "roi_templates.json",
        ANNOTATIONS_DIR / "coco_instances.json",
        ANNOTATIONS_DIR / "yolo" / "data.yaml",
    ]
    # 모든 필수 파일이 이미 존재하면 재생성하지 않고 바로 경로를 반환합니다.
    if all(p.exists() for p in required):
        return SAMPLES_DIR

    script = DATA_DIR / "generate_synthetic_assets.py"
    if not script.exists():
        raise FileNotFoundError(f"샘플 생성기를 찾을 수 없습니다: {script}")
    # 현재 인터프리터(sys.executable)로 생성기를 서브프로세스 실행하고 60초 타임아웃을 둡니다.
    proc = subprocess.run(
        [sys.executable, str(script)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=60,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"샘플 생성 실패:\n{proc.stderr}\n{proc.stdout}")
    return SAMPLES_DIR
