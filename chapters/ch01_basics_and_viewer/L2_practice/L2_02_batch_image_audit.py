"""L2_02. 배치 이미지 해상도·채널·무결성 감사 리포트 생성기.

`data/samples/*.png`와 `data/samples/batch_parts/*.png`를 전수 점검해
해상도, 채널 수, dtype, 파일 크기, 디코딩 성공 여부를 JSON 및 Markdown으로 출력합니다.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import BATCH_PARTS_DIR, ensure_samples, get_output_dir
from shared.grid_utils import make_grid_2x2
from shared.viewer import show_image


def audit_images(paths: list[Path]) -> list[dict[str, object]]:
    """이미지 경로 목록을 순회하며 디코딩 가능 여부와 shape/dtype/평균 밝기를 수집합니다."""
    records: list[dict[str, object]] = []
    for p in paths:
        size_bytes = p.stat().st_size if p.exists() else 0
        # IMREAD_UNCHANGED: 채널 수나 비트 깊이를 왜곡하지 않고 원본 그대로 감사하기 위함
        img = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
        if img is None:
            # 손상되었거나 지원하지 않는 파일은 예외로 중단하지 않고 FAIL 레코드로 기록합니다.
            records.append(
                {
                    "file": str(p.relative_to(REPO_ROOT)),
                    "ok": False,
                    "size_bytes": size_bytes,
                    "error": "imread returned None",
                }
            )
            continue
        h, w = img.shape[:2]
        channels = 1 if img.ndim == 2 else int(img.shape[2])
        records.append(
            {
                "file": str(p.relative_to(REPO_ROOT)),
                "ok": True,
                "width": int(w),
                "height": int(h),
                "channels": channels,
                "dtype": str(img.dtype),
                "size_bytes": size_bytes,
                "mean_intensity": round(float(img.mean()), 2),
            }
        )
    return records


def to_markdown(records: list[dict[str, object]]) -> str:
    """감사 레코드 목록을 사람이 읽기 쉬운 Markdown 표로 변환합니다."""
    lines = [
        "# 배치 이미지 무결성 감사 리포트",
        "",
        "| 파일 | 상태 | 해상도(WxH) | 채널 | dtype | 평균 밝기 | 크기(bytes) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in records:
        if r["ok"]:
            res = f"{r['width']}x{r['height']}"
            lines.append(
                f"| `{r['file']}` | OK | {res} | {r['channels']} | "
                f"`{r['dtype']}` | {r['mean_intensity']} | {r['size_bytes']:,} |"
            )
        else:
            lines.append(
                f"| `{r['file']}` | FAIL | - | - | - | - | {r['size_bytes']:,} |"
            )
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="배치 이미지 해상도·채널·무결성 감사")
    parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
    args = parser.parse_known_args()[0]

    samples_dir = ensure_samples()
    out_dir = get_output_dir("ch01")
    targets = sorted(samples_dir.glob("*.png")) + sorted(BATCH_PARTS_DIR.glob("*.png"))

    records = audit_images(targets)
    # 요약 JSON 지표: 전체 검사 수(total), 정상 수(ok_count), 실패 수(fail_count), 상세 목록
    summary = {
        "total": len(records),
        "ok_count": sum(1 for r in records if r["ok"]),
        "fail_count": sum(1 for r in records if not r["ok"]),
        "items": records,
    }

    json_path = out_dir / "L2_02_batch_audit.json"
    md_path = out_dir / "L2_02_batch_audit.md"
    json_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(to_markdown(records), encoding="utf-8")

    # batch_parts/ 상위 4장을 2x2 미리보기 그리드 PNG로 저장합니다.
    batch_imgs = []
    batch_titles = []
    for p in sorted(BATCH_PARTS_DIR.glob("*.png"))[:4]:
        arr = cv2.imread(str(p), cv2.IMREAD_COLOR)
        if arr is not None:
            batch_imgs.append(arr)
            batch_titles.append(p.name)
    if batch_imgs:
        grid = make_grid_2x2(batch_imgs, titles=batch_titles, tile_size=(360, 270))
        show_image(
            "ch01_l2_02_batch_preview",
            grid,
            save_path=out_dir / "L2_02_batch_preview.png",
            view_mode=args.view_mode,
        )

    print(
        f"Audited {summary['total']} images "
        f"(OK={summary['ok_count']}, FAIL={summary['fail_count']})"
    )
    print(f"JSON saved: {json_path}")
    print(f"Markdown saved: {md_path}")


if __name__ == "__main__":
    main()
