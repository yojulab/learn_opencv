"""Head(imshow) / Headless(imwrite·matplotlib) 통합 뷰어 어댑터 및 환경 진단기."""

from __future__ import annotations

import importlib.metadata as importlib_metadata
import os
import socket
import sys
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from shared.config import DEFAULT_VIEW_MODE, DEFAULT_WAIT_KEY_MS, get_output_dir


def _dist_version(name: str) -> str | None:
    """설치된 pip 패키지 버전을 조회하고, 미설치 시 None을 반환합니다."""
    try:
        return importlib_metadata.version(name)
    except importlib_metadata.PackageNotFoundError:
        return None


def _has_highgui_backend() -> bool:
    """OpenCV 빌드에 GTK/Qt/Cocoa 등 HighGUI 창 백엔드가 포함되어 있는지 확인합니다."""
    info = cv2.getBuildInformation()
    for key in ("GTK", "QT", "Cocoa", "Win32 UI"):
        for line in info.splitlines():
            up = line.upper()
            if key in line and ("YES" in up or "QT5" in up or "QT6" in up):
                return True
    return False


def diagnose_opencv_env() -> dict[str, Any]:
    """opencv-python과 opencv-python-headless 혼재 설치 여부와 GUI 가용성을 진단합니다."""
    head_ver = _dist_version("opencv-python")
    headless_ver = _dist_version("opencv-python-headless")
    contrib_ver = _dist_version("opencv-contrib-python")
    contrib_hl_ver = _dist_version("opencv-contrib-python-headless")

    installed = {
        k: v
        for k, v in {
            "opencv-python": head_ver,
            "opencv-python-headless": headless_ver,
            "opencv-contrib-python": contrib_ver,
            "opencv-contrib-python-headless": contrib_hl_ver,
        }.items()
        if v is not None
    }
    # head용과 headless용 패키지가 동시에 설치되면 cv2.namedWindow 등에서 충돌이 발생합니다.
    has_head = bool(head_ver or contrib_ver)
    has_headless = bool(headless_ver or contrib_hl_ver)
    conflict = has_head and has_headless
    warning = (
        "opencv-python과 opencv-python-headless가 동시에 설치되어 있습니다. "
        "하나만 남겨 설치 충돌(namedWindowImpl 오류 등)을 방지하세요."
        if conflict
        else None
    )
    has_highgui = _has_highgui_backend()
    return {
        "cv2_version": cv2.__version__,
        "installed": installed,
        "conflict": conflict,
        "has_highgui": has_highgui,
        "display_env": os.getenv("DISPLAY", ""),
        "can_show_gui": has_gui_display(),
        "warning": warning,
    }


def _probe_x11_display(display: str) -> bool:
    """DISPLAY 주소에 실제 X11 서버가 열려 있는지 짧은 타임아웃으로 점검합니다.

    DISPLAY 환경변수만 남아 있고 실제 X11 소켓/서버가 닫혀 있을 때 imshow가 멈추는 일을 막습니다.
    """
    if not display:
        return False
    # 로컬 Unix 소켓 형식 (예: ":0", ":1.0")
    if display.startswith(":"):
        disp_num = display[1:].split(".", 1)[0]
        return Path(f"/tmp/.X11-unix/X{disp_num}").exists()
    # 원격 TCP 형식 (예: "host.docker.internal:0")
    if ":" in display:
        host, rest = display.rsplit(":", 1)
        try:
            disp_num = int(rest.split(".", 1)[0])
        except ValueError:
            return False
        if not host:
            return False
        try:
            with socket.create_connection((host, 6000 + disp_num), timeout=0.15):
                return True
        except OSError:
            return False
    return False


def has_gui_display() -> bool:
    """현재 환경에서 블로킹/크래시 없이 cv2.imshow() 창을 띄울 수 있는지 반환합니다."""
    # CI 환경 및 Jupyter 노트북 커널에서는 GUI 창 대신 파일 저장/인라인 출력을 강제합니다.
    if os.getenv("CI", "").lower() in {"1", "true", "yes"}:
        return False
    if "ipykernel" in sys.modules:
        return False
    if sys.platform == "win32":
        return _has_highgui_backend()
    if sys.platform == "darwin":
        return _has_highgui_backend() and bool(os.getenv("TERM_PROGRAM") or os.getenv("DISPLAY"))
    # Linux(Docker 포함): HighGUI 빌드 여부 + DISPLAY + 실제 X11 서버 응답까지 모두 확인합니다.
    display = os.getenv("DISPLAY", "").strip()
    if not display or not _has_highgui_backend():
        return False
    return _probe_x11_display(display)


def resolve_view_mode(view_mode: str | None = None) -> str:
    """요청 모드(auto/head/headless)를 실제 실행 가능한 모드로 결정합니다."""
    mode = (view_mode or DEFAULT_VIEW_MODE or "auto").strip().lower()
    if mode not in {"auto", "head", "headless"}:
        raise ValueError(f"지원하지 않는 view_mode입니다: {mode!r} (auto|head|headless)")
    if mode == "headless":
        return "headless"
    # head를 요청했더라도 GUI 디스플레이가 없으면 크래시 대신 headless로 자동 폴백합니다.
    if mode == "head":
        return "head" if has_gui_display() else "headless"
    return "head" if has_gui_display() else "headless"


def _sanitize_filename(name: str) -> str:
    """윈도우 제목을 안전한 파일명으로 변환합니다 (영문/숫자/-/_만 허용)."""
    cleaned = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in name.strip())
    return cleaned.strip("_") or "image"


def show_image(
    win_name: str,
    img: np.ndarray,
    save_path: str | Path | None = None,
    view_mode: str | None = None,
    wait_ms: int | None = None,
    notebook_inline: bool = False,
) -> Path:
    """Head(imshow)와 Headless(imwrite/matplotlib)를 통합 처리합니다.

    어떤 환경에서도 블로킹/크래시 없이 결과를 PNG 파일로 먼저 저장하고 경로를 반환합니다.
    """
    out_path = (
        Path(save_path)
        if save_path is not None
        else get_output_dir() / f"{_sanitize_filename(win_name)}.png"
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # 뷰어 모드와 무관하게 산출물을 파일로 저장해 검증·재현성을 확보합니다.
    cv2.imwrite(str(out_path), img)

    effective = resolve_view_mode(view_mode)
    ms = DEFAULT_WAIT_KEY_MS if wait_ms is None else wait_ms

    if effective == "head":
        try:
            # WINDOW_NORMAL: 고해상도 이미지도 마우스로 창 크기 조절이 가능합니다.
            cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
            cv2.moveWindow(win_name, 80, 60)
            cv2.imshow(win_name, img)
            # 지정된 ms만큼 대기한 뒤 창을 자동으로 닫아 스크립트 멈춤을 방지합니다.
            cv2.waitKey(max(1, ms))
            cv2.destroyAllWindows()
        except cv2.error:
            # 런타임 HighGUI 예외가 발생해도 이미 파일이 저장되었으므로 안전하게 종료합니다.
            pass
    elif notebook_inline and "ipykernel" in sys.modules:
        import matplotlib.pyplot as plt

        # Matplotlib은 RGB 채널 순서를 기대하므로 BGR(또는 Gray) -> RGB로 변환합니다.
        rgb = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB if img.ndim == 2 else cv2.COLOR_BGR2RGB)
        plt.figure(figsize=(6, 4))
        plt.imshow(rgb)
        plt.title(win_name)
        plt.axis("off")
        plt.tight_layout()
        plt.show()

    return out_path
