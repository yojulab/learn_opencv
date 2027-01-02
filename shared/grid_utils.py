"""전/후 비교 2x2 그리드 생성 및 Pillow 연동 한글 텍스트 오버레이 유틸리티."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# macOS / Linux / Windows 환경에서 사용 가능한 한글 지원 폰트 후보 목록
FONT_CANDIDATES = (
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",
    "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "C:/Windows/Fonts/malgun.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)


def bgr_to_rgb(img: np.ndarray) -> np.ndarray:
    """OpenCV BGR(또는 Gray) 이미지를 Matplotlib/Pillow용 RGB (H, W, 3)로 변환합니다."""
    if img.ndim == 2:
        # 2D 그레이스케일(H, W)은 3채널 RGB(H, W, 3)로 확장합니다.
        return cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


def ensure_bgr(img: np.ndarray) -> np.ndarray:
    """단일 채널 또는 3/4채널 이미지를 항상 uint8 BGR 3채널 (H, W, 3)로 맞춥니다."""
    arr = np.asarray(img)
    if arr.dtype != np.uint8:
        # float32 등 다른 자료형은 0~255 범위로 클리핑해 오버플로우를 방지한 뒤 변환합니다.
        arr = np.clip(arr, 0, 255).astype(np.uint8)
    if arr.ndim == 2:
        return cv2.cvtColor(arr, cv2.COLOR_GRAY2BGR)
    if arr.ndim == 3 and arr.shape[2] == 4:
        # 알파(A) 채널이 포함된 BGRA 이미지에서 3채널 BGR만 추출합니다.
        return cv2.cvtColor(arr, cv2.COLOR_BGRA2BGR)
    return arr.copy()


def _load_font(font_size: int = 18) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """시스템에 설치된 첫 번째 한글 TTF/TTC 폰트를 로드하고, 없으면 기본 폰트로 대체합니다."""
    for candidate in FONT_CANDIDATES:
        if Path(candidate).exists():
            try:
                return ImageFont.truetype(candidate, size=font_size)
            except OSError:
                continue
    return ImageFont.load_default()


def draw_korean_text(
    img: np.ndarray,
    text: str,
    pos: tuple[int, int] = (12, 12),
    font_size: int = 20,
    color_bgr: tuple[int, int, int] = (255, 255, 255),
    bg_bgr: tuple[int, int, int] | None = (15, 23, 42),
) -> np.ndarray:
    """Pillow를 이용해 OpenCV BGR 이미지에 한글 깨짐 없이 텍스트를 그립니다.

    cv2.putText()는 기본 내장 폰트가 한글을 지원하지 않으므로 Pillow(RGB)로 왕복 변환합니다.
    """
    canvas = ensure_bgr(img)
    pil_img = Image.fromarray(cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(pil_img)
    font = _load_font(font_size)
    x, y = pos
    if bg_bgr is not None:
        # 텍스트 외곽 박스(bbox)를 계산해 배경 사각형을 먼저 그려 가독성을 높입니다.
        bbox = draw.textbbox((x, y), text, font=font)
        pad = 4
        # Pillow는 RGB 순서이므로 OpenCV의 BGR 튜플 순서를 (R, G, B)로 뒤집습니다.
        bg_rgb = (bg_bgr[2], bg_bgr[1], bg_bgr[0])
        draw.rectangle([bbox[0] - pad, bbox[1] - pad, bbox[2] + pad, bbox[3] + pad], fill=bg_rgb)
    fg_rgb = (color_bgr[2], color_bgr[1], color_bgr[0])
    draw.text((x, y), text, font=font, fill=fg_rgb)
    # Pillow 결과를 다시 OpenCV 표준인 BGR uint8 (H, W, 3) 배열로 반환합니다.
    return cv2.cvtColor(np.asarray(pil_img), cv2.COLOR_RGB2BGR)


def make_side_by_side(
    left: np.ndarray,
    right: np.ndarray,
    titles: tuple[str, str] = ("Before", "After"),
    tile_size: tuple[int, int] = (480, 360),
) -> np.ndarray:
    """두 이미지를 동일한 (w, h) 크기로 맞춘 뒤 가로 방향(np.hstack)으로 이어 붙입니다."""
    w, h = tile_size
    l_img = draw_korean_text(
        cv2.resize(ensure_bgr(left), (w, h)),
        titles[0],
        pos=(10, 10),
        font_size=18,
    )
    r_img = draw_korean_text(
        cv2.resize(ensure_bgr(right), (w, h)),
        titles[1],
        pos=(10, 10),
        font_size=18,
    )
    return np.hstack([l_img, r_img])


def make_grid_2x2(
    images: Sequence[np.ndarray],
    titles: Sequence[str] | None = None,
    tile_size: tuple[int, int] = (420, 300),
) -> np.ndarray:
    """최대 4장의 이미지를 2x2 비교 그리드((2*h, 2*w, 3) uint8 BGR)로 합성합니다."""
    w, h = tile_size
    tiles: list[np.ndarray] = []
    for idx in range(4):
        if idx < len(images):
            # cv2.resize()의 크기 인자는 NumPy shape(H, W)가 아닌 (W, H) 순서입니다.
            tile = cv2.resize(ensure_bgr(images[idx]), (w, h))
            label = titles[idx] if titles and idx < len(titles) else f"#{idx + 1}"
            tile = draw_korean_text(tile, label, pos=(10, 10), font_size=17)
        else:
            # 이미지가 4장 미만이면 빈 칸을 어두운 회색(24)으로 채워 shape를 맞춥니다.
            tile = np.full((h, w, 3), 24, dtype=np.uint8)
        tiles.append(tile)
    top = np.hstack([tiles[0], tiles[1]])
    bot = np.hstack([tiles[2], tiles[3]])
    return np.vstack([top, bot])
