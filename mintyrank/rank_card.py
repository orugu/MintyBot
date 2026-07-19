"""Level card image rendering (Pillow)."""

import io
import os
from typing import Optional

from PIL import Image, ImageDraw, ImageFont

_WIDTH, _HEIGHT = 900, 260
_AVATAR_SIZE = 180
_PAD = 40

_FONT_CANDIDATES_BOLD = [
    "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
_FONT_CANDIDATES_REGULAR = [
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def _load_font(candidates, size):
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _hex_to_rgb(hex_color: Optional[str]):
    hex_color = (hex_color or "#5865F2").lstrip("#")
    if len(hex_color) != 6:
        hex_color = "5865F2"
    try:
        return tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return (88, 101, 242)  # Discord blurple fallback


async def render_level_card(
    member,
    level: int,
    experience: int,
    max_experience: int,
    rank_position: Optional[int],
    card_color: Optional[str],
) -> io.BytesIO:
    """Render a PNG level card and return it as an in-memory buffer."""
    accent = _hex_to_rgb(card_color)
    bg = (35, 39, 42)

    img = Image.new("RGBA", (_WIDTH, _HEIGHT), bg)
    draw = ImageDraw.Draw(img)

    # Accent stripe on the left edge
    draw.rectangle([0, 0, 14, _HEIGHT], fill=accent)

    # Avatar
    avatar_bytes = await member.display_avatar.replace(size=256, format="png").read()
    avatar_img = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA").resize((_AVATAR_SIZE, _AVATAR_SIZE))
    mask = Image.new("L", (_AVATAR_SIZE, _AVATAR_SIZE), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, _AVATAR_SIZE, _AVATAR_SIZE), fill=255)
    avatar_x, avatar_y = _PAD, (_HEIGHT - _AVATAR_SIZE) // 2
    img.paste(avatar_img, (avatar_x, avatar_y), mask)
    draw.ellipse(
        [avatar_x - 4, avatar_y - 4, avatar_x + _AVATAR_SIZE + 4, avatar_y + _AVATAR_SIZE + 4],
        outline=accent, width=6,
    )

    # Text area
    text_x = avatar_x + _AVATAR_SIZE + 40
    name_font = _load_font(_FONT_CANDIDATES_BOLD, 42)
    small_font = _load_font(_FONT_CANDIDATES_REGULAR, 26)
    level_font = _load_font(_FONT_CANDIDATES_BOLD, 34)

    display_name = member.display_name[:20]
    draw.text((text_x, _PAD), display_name, font=name_font, fill=(255, 255, 255))

    rank_str = f"#{rank_position}" if rank_position else ""
    draw.text((text_x, _PAD + 55), f"Lv. {level}  {rank_str}", font=level_font, fill=accent)

    # XP bar
    bar_x, bar_y = text_x, _HEIGHT - _PAD - 30
    bar_w, bar_h = _WIDTH - text_x - _PAD, 30
    draw.rounded_rectangle([bar_x, bar_y, bar_x + bar_w, bar_y + bar_h], radius=15, fill=(60, 63, 66))
    ratio = min(1.0, experience / max_experience) if max_experience else 0.0
    if ratio > 0:
        fill_w = max(bar_h, int(bar_w * ratio))
        draw.rounded_rectangle([bar_x, bar_y, bar_x + fill_w, bar_y + bar_h], radius=15, fill=accent)
    draw.text((bar_x, bar_y - 35), f"{experience:,} / {max_experience:,} XP", font=small_font, fill=(200, 200, 200))

    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="PNG")
    buf.seek(0)
    return buf
