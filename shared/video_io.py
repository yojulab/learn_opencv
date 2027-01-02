"""안전한 VideoCapture / VideoWriter 컨텍스트 매니저 및 메타정보 추출기."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

import cv2


@dataclass(frozen=True)
class VideoMeta:
    """비디오 스트림 기본 메타데이터 (해상도, FPS, 총 프레임 수)."""

    source: str
    width: int
    height: int
    fps: float
    frame_count: int


def read_video_meta(cap: cv2.VideoCapture, source: str | int | Path = "") -> VideoMeta:
    """열려 있는 VideoCapture에서 해상도·FPS·총 프레임 수를 읽습니다."""
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
    # 일부 스트림이나 손상된 컨테이너는 FPS를 0으로 보고하므로 15.0으로 안전하게 대체합니다.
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
    """VideoCapture를 열고 예외 발생 여부와 관계없이 종료 시 release()를 호출합니다."""
    # 정수 인덱스(0 등)는 웹캠 장치 번호로, 문자열/Path는 파일·RTSP 경로로 처리합니다.
    src = int(source) if isinstance(source, int) else str(source)
    cap = cv2.VideoCapture(src)
    if not cap.isOpened():
        cap.release()
        raise RuntimeError(f"비디오 소스를 열 수 없습니다: {source}")
    try:
        yield cap
    finally:
        # 파일 핸들과 카메라 장치 점유를 반드시 해제합니다.
        cap.release()


@contextmanager
def open_video_writer(
    out_path: str | Path,
    fps: float,
    frame_size: tuple[int, int],
    codec: str = "mp4v",
) -> Iterator[cv2.VideoWriter]:
    """VideoWriter를 열고 종료 시 반드시 release()를 호출해 헤더 손상을 막습니다."""
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # FourCC 4문자 코덱 코드 생성 (예: "mp4v" -> MPEG-4 비디오)
    fourcc = cv2.VideoWriter_fourcc(*codec)
    # frame_size는 (width, height) 순서이며 실제 write() 프레임 크기와 정확히 일치해야 합니다.
    writer = cv2.VideoWriter(str(path), fourcc, max(1.0, float(fps)), frame_size)
    if not writer.isOpened():
        writer.release()
        raise RuntimeError(f"VideoWriter를 열 수 없습니다: {path} (codec={codec})")
    try:
        yield writer
    finally:
        writer.release()
