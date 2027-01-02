"""learn_opencv Definition of Done (DoD) 자동 검증 테스트."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
CHAPTERS_DIR = REPO_ROOT / "chapters"
DOCS_DIR = REPO_ROOT / "docs"
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
MERMAID_BLOCK_RE = re.compile(r"```mermaid\s*(.*?)```", re.DOTALL)


def _load_module(rel_path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_synthetic_assets_generation() -> None:
    """data/generate_synthetic_assets.py가 이미지·MP4·JSON/YOLO 샘플을 모두 생성하는지 검증합니다."""
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "data" / "generate_synthetic_assets.py")],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, f"Asset gen failed:\n{proc.stderr}\n{proc.stdout}"
    samples = REPO_ROOT / "data" / "samples"
    for name in (
        "lowlight_backlit_part.png",
        "tilted_panel.png",
        "noisy_part.png",
        "reference_clean_part.png",
        "defective_part.png",
        "panel_corners.json",
        "roi_templates.json",
    ):
        assert (samples / name).exists(), f"Missing sample: {name}"

    cap = cv2.VideoCapture(str(samples / "conveyor_3s.mp4"))
    assert cap.isOpened()
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    assert frame_count >= 30

    coco = json.loads((samples / "annotations" / "coco_instances.json").read_text(encoding="utf-8"))
    assert {"images", "annotations", "categories"}.issubset(coco.keys())
    assert (samples / "annotations" / "yolo" / "data.yaml").exists()


def test_shared_viewer_grid_and_video_io() -> None:
    """shared.viewer(auto/headless), grid_utils, video_io 핵심 동작을 검증합니다."""
    from shared import (
        SAMPLES_DIR,
        diagnose_opencv_env,
        draw_korean_text,
        ensure_samples,
        make_grid_2x2,
        open_video_capture,
        read_video_meta,
        resolve_view_mode,
        show_image,
    )

    ensure_samples()
    diag = diagnose_opencv_env()
    assert "cv2_version" in diag and "conflict" in diag and "installed" in diag
    assert resolve_view_mode("headless") == "headless"
    assert resolve_view_mode("auto") in {"head", "headless"}

    dummy = np.zeros((120, 160, 3), dtype=np.uint8)
    drawn = draw_korean_text(dummy, "한글 테스트", pos=(10, 10), font_size=18)
    assert drawn.shape == dummy.shape
    grid = make_grid_2x2([dummy, drawn], titles=["원본", "텍스트"], tile_size=(160, 120))
    assert grid.shape == (240, 320, 3)

    out_path = REPO_ROOT / "outputs" / "_dod_viewer_test.png"
    saved = show_image("dod_test", grid, save_path=out_path, view_mode="headless")
    assert saved.exists()

    with open_video_capture(SAMPLES_DIR / "conveyor_3s.mp4") as cap:
        meta = read_video_meta(cap, "conveyor_3s.mp4")
        assert meta.width > 0 and meta.height > 0 and meta.frame_count >= 30


def test_ch07_letterbox_and_bbox_roundtrip() -> None:
    """Ch.07 Letterbox 역좌표 복원 및 COCO↔YOLO 박스 변환 정합성을 단위 테스트합니다."""
    lb_mod = _load_module(
        "chapters/ch07_dl_prep_and_augmentation/L1_intro/L1_02_yolo_letterbox_padding.py",
        "opencv_ch07_letterbox",
    )
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    lb_img, ratio, pad = lb_mod.letterbox_image(img, new_shape=(640, 640))
    assert lb_img.shape == (640, 640, 3)
    orig_boxes = np.array([[100.0, 80.0, 320.0, 260.0]], dtype=np.float32)
    r = ratio[0] if isinstance(ratio, tuple) else float(ratio)
    dw, dh = pad
    scaled = np.array(
        [[100.0 * r + dw, 80.0 * r + dh, 320.0 * r + dw, 260.0 * r + dh]],
        dtype=np.float32,
    )
    restored = np.asarray(lb_mod.invert_letterbox_boxes(scaled, ratio, pad, (480, 640)), dtype=np.float32)
    assert np.allclose(restored, orig_boxes, atol=1.0)

    cv_mod = _load_module(
        "chapters/ch07_dl_prep_and_augmentation/L1_intro/L1_04_coco_yolo_bbox_convert.py",
        "opencv_ch07_bbox",
    )
    coco_box = (120.0, 90.0, 200.0, 150.0)
    yolo_box = cv_mod.coco_to_yolo_bbox(coco_box, 640, 480)
    back = cv_mod.yolo_to_coco_bbox(yolo_box, 640, 480)
    assert np.allclose(back, coco_box, atol=1e-3)


def test_ch06_mjpeg_fastapi_healthcheck() -> None:
    """Ch.06 L2_02 FastAPI MJPEG 뷰어의 /health, /, /frame.jpg, /stream.mjpg 엔드포인트를 검증합니다."""
    mjpeg_mod = _load_module(
        "chapters/ch06_video_and_streaming/L2_practice/L2_02_headless_mjpeg_web_viewer.py",
        "opencv_ch06_mjpeg",
    )
    with TestClient(mjpeg_mod.app) as client:
        r_health = client.get("/health")
        assert r_health.status_code == 200
        assert r_health.json().get("status") == "ok"
        assert client.get("/").status_code == 200
        r_frame = client.get("/frame.jpg")
        assert r_frame.status_code == 200
        assert r_frame.headers["content-type"].startswith("image/jpeg")
        r_stream = client.get("/stream.mjpg?max_frames=2")
        assert r_stream.status_code == 200
        assert "multipart/x-mixed-replace" in r_stream.headers["content-type"]


def test_l1_intro_notebooks_one_to_one() -> None:
    """모든 L1_intro/L1_*.py에 대응하는 .ipynb가 1:1 존재하고 L2/L3에는 .ipynb가 없어야 합니다."""
    l1_scripts = sorted(CHAPTERS_DIR.glob("ch*/L1_intro/L1_*.py"))
    assert len(l1_scripts) == 34, f"Expected 34 L1_intro scripts, found {len(l1_scripts)}"
    for py_path in l1_scripts:
        assert py_path.with_suffix(".ipynb").exists(), f"Missing Jupytext notebook: {py_path}"

    for level in ("L2_practice", "L3_advanced"):
        unexpected = list(CHAPTERS_DIR.glob(f"ch*/{level}/*.ipynb"))
        assert not unexpected, f"Unexpected notebooks inside {level}: {unexpected}"


def test_all_chapter_scripts_run_headless() -> None:
    """VIEW_MODE=headless 환경에서 모든 Ch.01~Ch.07 스크립트가 Exit Code 0으로 종료되어야 합니다."""
    scripts = sorted(CHAPTERS_DIR.glob("ch*/L*/*.py"))
    assert len(scripts) == 50, f"Expected 50 chapter scripts, found {len(scripts)}"
    env = os.environ.copy()
    env["VIEW_MODE"] = "headless"
    for script in scripts:
        proc = subprocess.run(
            [sys.executable, str(script), "--view-mode", "headless"],
            cwd=str(REPO_ROOT),
            env=env,
            capture_output=True,
            text=True,
            timeout=90,
        )
        assert proc.returncode == 0, (
            f"Script failed: {script.relative_to(REPO_ROOT)}\n"
            f"STDERR:\n{proc.stderr}\nSTDOUT:\n{proc.stdout}"
        )


def test_readmes_workflows_and_web_ppt_standards() -> None:
    """표준 README, 워크플로(develop 제외), Book/시간 문구 0건, 순수 SVG 웹 PPT를 검증합니다."""
    # 1. Root README 4-section template
    root_readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    for heading in (
        "## 1. 전체 학습 아키텍처",
        "## 2. 표준 디렉터리 구조 및 허브 문서",
        "## 3. 챕터별 교안 및 실습 코드 맵",
        "## 4. 설치 및 실행 가이드",
    ):
        assert heading in root_readme, f"Missing heading in README.md: {heading}"
    assert len(MERMAID_BLOCK_RE.findall(root_readme)) >= 2

    # 2. All hub/chapter/subchapter READMEs have Mermaid (no HTML) and table
    required_readmes = [
        REPO_ROOT / "README.md",
        CHAPTERS_DIR / "README.md",
        DOCS_DIR / "README.md",
        REPO_ROOT / "shared" / "README.md",
        REPO_ROOT / "data" / "README.md",
        REPO_ROOT / "dockers" / "README.md",
        REPO_ROOT / "etc" / "README.md",
    ]
    for ch_dir in sorted(CHAPTERS_DIR.glob("ch*")):
        if not ch_dir.is_dir():
            continue
        required_readmes.append(ch_dir / "README.md")
        for sub_dir in sorted(ch_dir.iterdir()):
            if sub_dir.is_dir() and sub_dir.name.startswith("L"):
                required_readmes.append(sub_dir / "README.md")

    errors: list[str] = []
    for path in required_readmes:
        if not path.exists():
            errors.append(f"MISSING: {path.relative_to(REPO_ROOT)}")
            continue
        text = path.read_text(encoding="utf-8")
        blocks = MERMAID_BLOCK_RE.findall(text)
        if not blocks:
            errors.append(f"NO MERMAID: {path.relative_to(REPO_ROOT)}")
        for blk in blocks:
            if "<br" in blk.lower() or "<b>" in blk.lower():
                errors.append(f"HTML IN MERMAID: {path.relative_to(REPO_ROOT)}")
        if "| :---" not in text and "| :---:" not in text and "|---" not in text:
            errors.append(f"NO TABLE: {path.relative_to(REPO_ROOT)}")
    assert not errors, "README check failed:\n" + "\n".join(errors)

    # 3. Relative markdown links
    md_files = [
        REPO_ROOT / "README.md",
        REPO_ROOT / "data" / "README.md",
        REPO_ROOT / "dockers" / "README.md",
        REPO_ROOT / "etc" / "README.md",
        REPO_ROOT / "shared" / "README.md",
        *sorted(DOCS_DIR.glob("*.md")),
        *sorted(CHAPTERS_DIR.rglob("*.md")),
    ]
    broken_md: list[str] = []
    for md_path in [p for p in md_files if p.exists()]:
        text = md_path.read_text(encoding="utf-8")
        for m in LINK_RE.finditer(text):
            target = m.group(1).strip()
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target_clean = target.split("#", 1)[0]
            if target_clean and not (md_path.parent / target_clean).resolve().exists():
                broken_md.append(f"{md_path.relative_to(REPO_ROOT)} -> {target}")
    assert not broken_md, "Broken markdown links:\n" + "\n".join(broken_md)

    # 4. Workflows exclude develop
    wf_files = sorted((REPO_ROOT / ".github" / "workflows").glob("*.yml"))
    assert len(wf_files) == 2
    for wf in wf_files:
        assert "develop" not in wf.read_text(encoding="utf-8"), f"'develop' found in {wf}"

    # 5. Zero Book numbering & duration tokens outside etc/legacy* and tests/test_dod.py
    book_re = re.compile(r"\bbook\s*[_-]?\s*[0-9]+\b", re.IGNORECASE)
    dur_tokens = ("48시간", "56시간", "6일", "7일", "08:00:00", "(0.5h)", "일일 과제")
    text_exts = {".py", ".ipynb", ".md", ".html", ".css", ".js", ".yml", ".yaml", ".toml", ".example"}
    skip_dirs = {".git", ".pytest_cache", ".ruff_cache", "__pycache__", "outputs", "samples"}
    bad_hits: list[str] = []
    for p in sorted(REPO_ROOT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(REPO_ROOT)
        if any(part in skip_dirs for part in rel.parts) or str(rel).startswith("etc/legacy"):
            continue
        if rel == Path("tests/test_dod.py"):
            continue
        if re.search(r"book[0-9]", p.name, re.IGNORECASE):
            bad_hits.append(f"FILENAME_BOOK: {rel}")
        if p.suffix.lower() not in text_exts:
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if book_re.search(txt):
            bad_hits.append(f"BOOK_LABEL: {rel}")
        for tok in dur_tokens:
            if tok in txt:
                bad_hits.append(f"DURATION({tok}): {rel}")
    assert not bad_hits, "Forbidden text/filename hits:\n" + "\n".join(bad_hits)

    # 6. Web PPT Home card & pure-SVG integrity
    index_html = (DOCS_DIR / "index.html").read_text(encoding="utf-8")
    m_sub = re.search(r'<p class="home-sub">(.*?)</p>', index_html, re.DOTALL)
    assert m_sub and "Part 1" not in m_sub.group(1)
    assert ">선수 지식<" in index_html
    for banned in ("초급자 선수 지식", "실행 환경", "실행 ("):
        assert banned not in index_html, f"Banned hero text {banned!r} in docs/index.html"

    ppt_files = [
        *sorted(DOCS_DIR.glob("*.html")),
        *sorted(DOCS_DIR.glob("*.js")),
        *sorted((DOCS_DIR / "slides").glob("*.js")),
        *sorted((DOCS_DIR / "viz").glob("*.html")),
    ]
    for pf in ppt_files:
        txt = pf.read_text(encoding="utf-8")
        low = txt.lower()
        for tok in (
            "카툰",
            "cartoon",
            "실습 미션",
            "모범 답안",
            "buildlabslide",
            'class="mermaid"',
            "<foreignobject",
            "cdn.jsdelivr.net/npm/mermaid",
        ):
            assert tok not in low, f"Forbidden PPT token {tok!r} in {pf.relative_to(REPO_ROOT)}"
        if pf.parent.name == "viz":
            assert "<svg" in txt and "</svg>" in txt, f"Missing SVG in {pf.relative_to(REPO_ROOT)}"

    gh_re = re.compile(r"https://github\.com/yojulab/learn_opencv/(?:blob|tree)/main/([A-Za-z0-9_./-]+)")
    pill_re = re.compile(
        r"codeLinkPill\(\s*['\"](?:ipynb|py|l2|l3|doc|viz)['\"]\s*,\s*['\"][^'\"]+['\"]\s*,\s*['\"]([^'\"]+)['\"]"
    )
    local_re = re.compile(r'(?:href|src)="((?!https?://|mailto:|#|data:)[^"\'#]+)')
    broken_ppt: list[str] = []
    for pf in [
        DOCS_DIR / "index.html",
        DOCS_DIR / "prologue.html",
        DOCS_DIR / "lecture.html",
        *sorted((DOCS_DIR / "slides").glob("*.js")),
        *sorted((DOCS_DIR / "viz").glob("*.html")),
    ]:
        txt = pf.read_text(encoding="utf-8")
        for rel in gh_re.findall(txt):
            rel = rel.rstrip(".,);'\"")
            if not (REPO_ROOT / rel).exists():
                broken_ppt.append(f"{pf.relative_to(REPO_ROOT)} -> GH:{rel}")
        for rel in pill_re.findall(txt):
            if rel.startswith("http"):
                continue
            is_doc_page = rel.startswith("viz/") or rel in ("index.html", "prologue.html", "lecture.html")
            target = (DOCS_DIR / rel) if is_doc_page else (REPO_ROOT / rel)
            if not target.exists():
                broken_ppt.append(f"{pf.relative_to(REPO_ROOT)} -> PILL:{rel}")
        if pf.suffix == ".html":
            for rel in local_re.findall(txt):
                if not (pf.parent / rel.split("?", 1)[0]).resolve().exists():
                    broken_ppt.append(f"{pf.relative_to(REPO_ROOT)} -> LOCAL:{rel}")
    assert not broken_ppt, "Broken Web PPT links:\n" + "\n".join(broken_ppt)
