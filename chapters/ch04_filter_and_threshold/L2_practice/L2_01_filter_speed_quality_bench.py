"""L2_01. 공간 필터 속도·품질(PSNR) 벤치마크 리포트.

커널 크기(3, 5, 7)별로 Box, Gaussian, Median, Bilateral 필터의
PSNR(dB)과 평균 지연시간(ms)을 측정해 Markdown 테이블 및 JSON으로 저장합니다.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Callable

import cv2
import numpy as np

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir
from shared.grid_utils import make_grid_2x2
from shared.viewer import show_image


def benchmark_filter(
    name: str,
    ksize: int,
    fn: Callable[[np.ndarray], np.ndarray],
    noisy: np.ndarray,
    clean: np.ndarray,
    repeats: int,
) -> tuple[dict[str, Any], np.ndarray]:
    """단일 필터의 평균 실행 시간(ms)과 PSNR(dB)을 측정합니다."""
    # 첫 호출의 초기화·캐시 워밍업 지연을 배제하기 위해 1회 미리 실행합니다.
    _ = fn(noisy)  # warm-up
    t0 = time.perf_counter()
    out = noisy
    for _ in range(repeats):
        out = fn(noisy)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0 / max(1, repeats)
    psnr = float(cv2.PSNR(clean, out))
    row = {
        "filter": name,
        "ksize": ksize,
        "psnr_db": round(psnr, 2),
        "latency_ms": round(elapsed_ms, 3),
    }
    return row, out


def to_markdown_table(rows: list[dict[str, Any]]) -> str:
    """벤치마크 결과를 Markdown 표 문자열로 변환합니다."""
    lines = [
        "| 필터 | 커널 크기 | PSNR (dB) | 평균 지연시간 (ms) |",
        "| :--- | :---: | :---: | :---: |",
    ]
    for r in rows:
        lines.append(
            f"| {r['filter']} | {r['ksize']} | {r['psnr_db']:.2f} | {r['latency_ms']:.3f} |"
        )
    return "\n".join(lines) + "\n"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="공간 필터 PSNR/지연시간 벤치마크")
    parser.add_argument("--repeats", type=int, default=5, help="반복 측정 횟수")
    parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
    return parser.parse_known_args()[0]


def main() -> None:
    args = parse_args()
    samples_dir = ensure_samples()
    clean = cv2.imread(str(samples_dir / "reference_clean_part.png"))
    noisy = cv2.imread(str(samples_dir / "noisy_part.png"))
    if clean is None or noisy is None:
        raise FileNotFoundError("reference_clean_part.png 또는 noisy_part.png 로드 실패")

    base_psnr = round(float(cv2.PSNR(clean, noisy)), 2)
    rows: list[dict[str, Any]] = []
    preview: dict[str, np.ndarray] = {}

    for k in (3, 5, 7):
        # 람다 기본 인자(kk=k)로 루프 변수 늦은 바인딩(late binding) 버그를 방지합니다.
        specs: list[tuple[str, Callable[[np.ndarray], np.ndarray]]] = [
            ("Box", lambda im, kk=k: cv2.blur(im, (kk, kk))),
            ("Gaussian", lambda im, kk=k: cv2.GaussianBlur(im, (kk, kk), 0)),
            ("Median", lambda im, kk=k: cv2.medianBlur(im, kk)),
            ("Bilateral", lambda im, kk=k: cv2.bilateralFilter(im, kk + 2, 60, 60)),
        ]
        for fname, fn in specs:
            row, out = benchmark_filter(fname, k, fn, noisy, clean, args.repeats)
            rows.append(row)
            if k == 5:
                preview[fname] = out

    md = to_markdown_table(rows)
    out_dir = get_output_dir("ch04")
    md_path = out_dir / "l2_01_filter_bench.md"
    json_path = out_dir / "l2_01_filter_bench.json"
    md_path.write_text(
        f"# 필터 벤치마크 (원본 Noisy PSNR={base_psnr} dB)\n\n{md}",
        encoding="utf-8",
    )
    # JSON 요약 지표: 기준 노이즈 PSNR, 반복 횟수, 필터/커널별 품질·속도 측정 결과
    payload = {"baseline_noisy_psnr_db": base_psnr, "repeats": args.repeats, "results": rows}
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    best = max(rows, key=lambda r: r["psnr_db"])
    grid = make_grid_2x2(
        [noisy, preview["Gaussian"], preview["Median"], preview["Bilateral"]],
        titles=[
            f"Noisy ({base_psnr:.1f}dB)",
            f"Gaussian k=5 ({cv2.PSNR(clean, preview['Gaussian']):.1f}dB)",
            f"Median k=5 ({cv2.PSNR(clean, preview['Median']):.1f}dB)",
            f"Bilateral k=5 ({cv2.PSNR(clean, preview['Bilateral']):.1f}dB)",
        ],
    )
    img_path = show_image(
        "L2_01_filter_speed_quality_bench",
        grid,
        save_path=out_dir / "l2_01_bench_visual.png",
        view_mode=args.view_mode,
    )
    print(md)
    print(
        f"최고 PSNR 조합: {best['filter']} k={best['ksize']} "
        f"({best['psnr_db']} dB, {best['latency_ms']} ms)"
    )
    print(f"저장 완료: {md_path}, {json_path}, {img_path}")


if __name__ == "__main__":
    main()
