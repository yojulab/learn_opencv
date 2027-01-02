"""L2-01: 멀티스레드(threading + bounded queue.Queue) Producer-Consumer 스트림 리더."""

from __future__ import annotations

import argparse
import json
import queue
import sys
import threading
import time
from pathlib import Path

import cv2

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir
from shared.grid_utils import draw_korean_text
from shared.video_io import open_video_capture, read_video_meta
from shared.viewer import show_image


class ThreadedStreamReader:
    """I/O 디코딩(생산자)과 영상 처리/추론(소비자)을 분리하는 유한 큐 스트림 리더."""

    def __init__(self, source: str | Path, queue_size: int = 8, drop_oldest: bool = True) -> None:
        self.source = Path(source)
        # maxsize로 메모리 폭주를 막고 drop_oldest=True로 실시간 최신 프레임을 우선 유지합니다.
        self.frame_queue: queue.Queue[tuple[int, float, object] | None] = queue.Queue(
            maxsize=queue_size
        )
        self.drop_oldest = drop_oldest
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self.frames_read = 0
        self.frames_dropped = 0
        self.max_queue_depth = 0

    def start(self) -> ThreadedStreamReader:
        """백그라운드 디코딩 데몬 스레드를 시작합니다."""
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._producer_loop, daemon=True)
        self._thread.start()
        return self

    def _producer_loop(self) -> None:
        """프레임을 읽어 (인덱스, 적재 시각, BGR 배열) 튜플로 큐에 넣는 생산자 루프."""
        idx = 0
        try:
            with open_video_capture(self.source) as cap:
                while not self._stop_event.is_set():
                    ret, frame = cap.read()
                    if not ret:
                        break
                    ts = time.perf_counter()
                    item = (idx, ts, frame)
                    if self.drop_oldest:
                        # 큐가 가득 찼으면 가장 오래된 프레임을 버리고 최신 프레임을 삽입합니다.
                        while True:
                            try:
                                self.frame_queue.put_nowait(item)
                                break
                            except queue.Full:
                                try:
                                    self.frame_queue.get_nowait()
                                    self.frames_dropped += 1
                                except queue.Empty:
                                    pass
                    else:
                        self.frame_queue.put(item, timeout=1.0)
                    self.frames_read += 1
                    self.max_queue_depth = max(self.max_queue_depth, self.frame_queue.qsize())
                    idx += 1
        finally:
            # 종료 신호(sentinel) None을 큐에 넣어 소비자가 무한 대기하지 않도록 합니다.
            try:
                self.frame_queue.put(None, timeout=1.0)
            except queue.Full:
                try:
                    self.frame_queue.get_nowait()
                except queue.Empty:
                    pass
                self.frame_queue.put_nowait(None)

    def read(self, timeout: float = 1.0) -> tuple[int, float, object] | None:
        """큐에서 프레임 하나를 꺼냅니다. None 반환 시 스트림 종료를 의미합니다."""
        return self.frame_queue.get(timeout=timeout)

    def stop(self) -> None:
        """생산자 스레드 종료를 요청하고 최대 2초간 합류(join)를 기다립니다."""
        self._stop_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=2.0)


def main() -> None:
    parser = argparse.ArgumentParser(description="멀티스레드 Producer-Consumer 스트림 리더 실습")
    parser.add_argument("--source", type=str, default=None, help="입력 비디오 경로")
    parser.add_argument("--queue-size", type=int, default=6, help="유한 큐 최대 크기")
    parser.add_argument("--consumer-delay-ms", type=float, default=8.0, help="소비자 처리 지연(ms)")
    parser.add_argument("--view-mode", choices=("auto", "head", "headless"), default=None)
    args = parser.parse_known_args()[0]

    samples_dir = ensure_samples()
    src_path = Path(args.source) if args.source else samples_dir / "conveyor_3s.mp4"
    out_dir = get_output_dir("ch06")

    with open_video_capture(src_path) as cap:
        meta = read_video_meta(cap, source=src_path)

    reader = ThreadedStreamReader(src_path, queue_size=max(1, args.queue_size), drop_oldest=True)
    t0 = time.perf_counter()
    reader.start()

    consumed = 0
    latencies_ms: list[float] = []
    last_frame = None

    try:
        while True:
            item = reader.read(timeout=2.0)
            if item is None:
                break
            idx, enqueued_ts, frame = item
            # 가벼운 소비자 연산(블러 + 지연 시뮬레이션)
            _ = cv2.GaussianBlur(frame, (5, 5), 0)
            if args.consumer_delay_ms > 0:
                time.sleep(args.consumer_delay_ms / 1000.0)
            # 큐 적재 시각부터 처리 완료까지 걸린 지연시간(ms)을 기록합니다.
            latencies_ms.append((time.perf_counter() - enqueued_ts) * 1000.0)
            consumed += 1
            last_frame = draw_korean_text(
                frame,
                f"Frame #{idx:02d} | Queue max={reader.max_queue_depth}",
                pos=(10, 10),
                font_size=16,
            )
    finally:
        reader.stop()

    elapsed = max(1e-6, time.perf_counter() - t0)
    # 통계 JSON: 읽은/처리/드롭 프레임 수, 최대 큐 깊이, 실효 FPS, 평균 지연시간(ms)
    stats = {
        "source": str(src_path),
        "video_fps": meta.fps,
        "queue_size": max(1, args.queue_size),
        "consumer_delay_ms": args.consumer_delay_ms,
        "frames_read": reader.frames_read,
        "frames_consumed": consumed,
        "frames_dropped": reader.frames_dropped,
        "max_queue_depth": reader.max_queue_depth,
        "effective_fps": round(consumed / elapsed, 2),
        "avg_latency_ms": round(sum(latencies_ms) / max(1, len(latencies_ms)), 2),
        "elapsed_sec": round(elapsed, 3),
    }

    stats_path = out_dir / "L2_01_stream_stats.json"
    stats_path.write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")

    if last_frame is not None:
        show_image(
            "ch06_L2_01_threaded_reader",
            last_frame,
            save_path=out_dir / "L2_01_last_frame.png",
            view_mode=args.view_mode,
        )

    print(f"[L2-01] 통계 저장: {stats_path}")
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
