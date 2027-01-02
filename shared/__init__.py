"""learn_opencv 공통 패키지.

각 챕터 스크립트(L1/L2/L3)에서 반복 사용하는 경로·시드, 뷰어 어댑터,
그리드/한글 텍스트 유틸, 비디오 I/O 헬퍼를 한곳에서 재수출(re-export)합니다.
"""

from shared.config import (
    ANNOTATIONS_DIR,
    BATCH_PARTS_DIR,
    DATA_DIR,
    OUTPUT_DIR,
    REPO_ROOT,
    SAMPLES_DIR,
    ensure_samples,
    get_output_dir,
    set_seed,
)
from shared.grid_utils import (
    bgr_to_rgb,
    draw_korean_text,
    ensure_bgr,
    make_grid_2x2,
    make_side_by_side,
)
from shared.video_io import VideoMeta, open_video_capture, open_video_writer, read_video_meta
from shared.viewer import diagnose_opencv_env, has_gui_display, resolve_view_mode, show_image

# `from shared import *` 사용 시 노출할 공개 API 목록을 명시적으로 고정합니다.
__all__ = [
    "ANNOTATIONS_DIR",
    "BATCH_PARTS_DIR",
    "DATA_DIR",
    "OUTPUT_DIR",
    "REPO_ROOT",
    "SAMPLES_DIR",
    "VideoMeta",
    "bgr_to_rgb",
    "diagnose_opencv_env",
    "draw_korean_text",
    "ensure_bgr",
    "ensure_samples",
    "get_output_dir",
    "has_gui_display",
    "make_grid_2x2",
    "make_side_by_side",
    "open_video_capture",
    "open_video_writer",
    "read_video_meta",
    "resolve_view_mode",
    "set_seed",
    "show_image",
]
