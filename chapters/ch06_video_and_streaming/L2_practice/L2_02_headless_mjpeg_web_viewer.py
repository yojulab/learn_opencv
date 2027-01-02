"""L2-02: Headless 환경용 FastAPI MJPEG 스트리밍 웹 뷰어.

CLI 기본 실행은 self-check 모드(프레임 1장 디코딩·JPEG 저장·상태 출력 후 종료)이며,
`--serve` 옵션을 주면 Uvicorn으로 실시간 MJPEG 미리보기 서버를 기동합니다.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from typing import Iterator

import cv2
import numpy as np
from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse, Response, StreamingResponse

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir
from shared.grid_utils import draw_korean_text
from shared.video_io import open_video_capture, read_video_meta
from shared.viewer import show_image

app = FastAPI(title="learn_opencv MJPEG Web Viewer", version="1.0.0")


def _default_video_path() -> Path:
    return ensure_samples() / "conveyor_3s.mp4"


def _encode_jpeg(frame: np.ndarray, quality: int = 85) -> bytes:
    """BGR uint8 프레임을 메모리상 JPEG 바이트로 압축합니다 (디스크 I/O 생략)."""
    ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), int(quality)])
    if not ok:
        raise RuntimeError("JPEG 인코딩에 실패했습니다.")
    return buf.tobytes()


def _read_single_frame(
    video_path: Path | None = None,
    frame_index: int = 0,
) -> tuple[np.ndarray, dict]:
    """지정 인덱스로 시크(seek)해 단일 BGR 프레임과 비디오 메타데이터를 반환합니다."""
    src = video_path or _default_video_path()
    with open_video_capture(src) as cap:
        meta = read_video_meta(cap, source=src)
        target = max(0, min(frame_index, max(0, meta.frame_count - 1)))
        cap.set(cv2.CAP_PROP_POS_FRAMES, target)
        ret, frame = cap.read()
        if not ret:
            raise RuntimeError(f"프레임을 읽을 수 없습니다: {src} (index={target})")
        info = {
            "source": str(src),
            "width": meta.width,
            "height": meta.height,
            "fps": meta.fps,
            "frame_count": meta.frame_count,
            "frame_index": target,
        }
        return frame, info


def _mjpeg_generator(max_frames: int = 10, quality: int = 80) -> Iterator[bytes]:
    """HTTP multipart/x-mixed-replace 규격의 MJPEG 프레임 바이트 제너레이터."""
    src = _default_video_path()
    sent = 0
    target = max(1, min(int(max_frames), 300))
    with open_video_capture(src) as cap:
        while sent < target:
            ret, frame = cap.read()
            if not ret:
                # 영상 끝에 도달하면 0번 프레임으로 되감아 연속 스트림을 유지합니다.
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, frame = cap.read()
                if not ret:
                    break
            annotated = draw_korean_text(
                frame,
                f"MJPEG #{sent + 1}/{target}",
                pos=(10, 10),
                font_size=16,
            )
            payload = _encode_jpeg(annotated, quality=quality)
            # boundary=frame 헤더로 각 JPEG 청크의 경계와 길이를 브라우저에 알립니다.
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n"
                + f"Content-Length: {len(payload)}\r\n\r\n".encode("ascii")
                + payload
                + b"\r\n"
            )
            sent += 1
            time.sleep(0.01)


@app.get("/health")
def health() -> dict[str, object]:
    """헬스체크 엔드포인트: 서비스 상태와 샘플 비디오 존재 여부를 반환합니다."""
    src = _default_video_path()
    return {
        "status": "ok",
        "service": "mjpeg_web_viewer",
        "source": str(src),
        "exists": src.exists(),
    }


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    """<img> 태그로 MJPEG 스트림을 즉시 표시하는 최소 HTML 뷰어 페이지."""
    return (
        "<!doctype html>"
        "<html lang='ko'><head><meta charset='utf-8'>"
        "<title>learn_opencv MJPEG Viewer</title>"
        "<style>body{font-family:sans-serif;background:#0f172a;color:#f8fafc;padding:24px;}"
        "img{max-width:640px;border:1px solid #334155;border-radius:8px;}</style></head>"
        "<body><h1>Headless MJPEG 스트리밍 뷰어</h1>"
        "<p><a href='/health' style='color:#38bdf8;'>/health</a> | "
        "<a href='/frame.jpg' style='color:#38bdf8;'>/frame.jpg</a></p>"
        "<img src='/stream.mjpg?max_frames=30' alt='MJPEG Stream'/></body></html>"
    )


@app.get("/frame.jpg")
def frame_jpg(frame_index: int = Query(default=0, ge=0)) -> Response:
    """단일 프레임을 image/jpeg 응답으로 반환합니다."""
    frame, _ = _read_single_frame(frame_index=frame_index)
    payload = _encode_jpeg(frame, quality=85)
    return Response(content=payload, media_type="image/jpeg")


@app.get("/stream.mjpg")
def stream_mjpg(max_frames: int = Query(default=10, ge=1, le=300)) -> StreamingResponse:
    """실시간 MJPEG 스트림(multipart/x-mixed-replace)을 반환합니다."""
    return StreamingResponse(
        _mjpeg_generator(max_frames=max_frames),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Headless FastAPI MJPEG 스트리밍 웹 뷰어")
    parser.add_argument("--serve", action="store_true", help="Uvicorn HTTP 서버 실행")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="바인드 호스트")
    parser.add_argument("--port", type=int, default=8000, help="바인드 포트")
    parser.add_argument("--view-mode", choices=("auto", "head", "headless"), default=None)
    args = parser.parse_known_args()[0]

    if args.serve:
        import uvicorn

        print(f"[L2-02] MJPEG 서버 시작: http://{args.host}:{args.port}")
        uvicorn.run(app, host=args.host, port=args.port)
        return

    # 기본 실행(self-check): 서버를 띄우지 않고 JPEG 인코딩과 미리보기 저장만 검증 후 종료합니다.
    out_dir = get_output_dir("ch06")
    frame, info = _read_single_frame(frame_index=0)
    jpeg_bytes = _encode_jpeg(frame, quality=85)
    preview_jpg = out_dir / "L2_02_mjpeg_preview.jpg"
    preview_jpg.write_bytes(jpeg_bytes)
    show_image(
        "ch06_L2_02_mjpeg_preview",
        frame,
        save_path=out_dir / "L2_02_mjpeg_preview.png",
        view_mode=args.view_mode,
    )
    print(f"[L2-02] self-check OK: {info['width']}x{info['height']} @ {info['fps']:.1f}fps")
    print(f"[L2-02] JPEG 미리보기 저장: {preview_jpg} ({len(jpeg_bytes)} bytes)")


if __name__ == "__main__":
    main()
