"""안전한 VideoCapture / VideoWriter 컨텍스트 매니저 및 메타정보 추출기."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

import cv2


@dataclass(frozen=True)
class VideoMeta:
    """비디오 스트림 기본 메타데이터."""

    source: str
    width: int
    height: int
    fps: float
    frame_count: int


def read_video_meta(cap: cv2.VideoCapture, source: str | int | Path = "") -> VideoMeta:
    """열려 있는 VideoCapture에서 해상도·FPS·총 프레임 수를 읽습니다."""
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
    if fps <= 0.0:
        fps = 15.0
    return VideoMeta(
        source=str(source),
        width=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
        height=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        fps=fps,
        frame_count=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
    )


@contextmanager
def open_video_capture(source: str | int | Path) -> Iterator[cv2.VideoCapture]:
    """VideoCapture를 열고 종료 시 반드시 release()를 호출합니다."""
    src = int(source) if isinstance(source, int) else str(source)
    cap = cv2.VideoCapture(src)
    if not cap.isOpened():
        cap.release()
        raise RuntimeError(f"비디오 소스를 열 수 없습니다: {source}")
    try:
        yield cap
    finally:
        cap.release()


@contextmanager
def open_video_writer(
    out_path: str | Path,
    fps: float,
    frame_size: tuple[int, int],
    codec: str = "mp4v",
) -> Iterator[cv2.VideoWriter]:
    """VideoWriter를 열고 종료 시 반드시 release()를 호출합니다."""
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*codec)
    writer = cv2.VideoWriter(str(path), fourcc, max(1.0, float(fps)), frame_size)
    if not writer.isOpened():
        writer.release()
        raise RuntimeError(f"VideoWriter를 열 수 없습니다: {path} (codec={codec})")
    try:
        yield writer
    finally:
        writer.release()
