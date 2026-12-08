"""Rendering primitives for colored ASCII art."""

from __future__ import annotations

import html
from pathlib import Path

from PIL import Image, ImageOps

DEFAULT_CHARSET = "@%#*+=-:. "
DEFAULT_BACKGROUND = "#000000"


def _parse_color(value: str) -> tuple[int, int, int]:
    value = value.strip().removeprefix("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    if len(value) != 6:
        raise ValueError("Color must be #RGB or #RRGGBB.")
    try:
        return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))
    except ValueError as exc:
        raise ValueError("Color must be #RGB or #RRGGBB.") from exc


def _prepare_image(
    source: str | Path | Image.Image,
    width: int,
    background: str,
) -> Image.Image:
    if width < 1:
        raise ValueError("width must be at least 1")

    if isinstance(source, Image.Image):
        image = source.copy()
    else:
        with Image.open(source) as opened:
            image = opened.copy()

    image = ImageOps.exif_transpose(image).convert("RGBA")
    bg = _parse_color(background)
    canvas = Image.new("RGBA", image.size, (*bg, 255))
    image = Image.alpha_composite(canvas, image).convert("RGB")

    source_width, source_height = image.size
    if source_width == 0 or source_height == 0:
        raise ValueError("Image has no pixels.")

    # Monospace characters are roughly twice as tall as they are wide.
    height = max(1, round(width * source_height / source_width * 0.5))
    return image.resize((width, height), Image.Resampling.LANCZOS)


def _luminance(rgb: tuple[int, int, int]) -> float:
    red, green, blue = rgb
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def _render_rows(
    source: str | Path | Image.Image,
    width: int,
    charset: str,
    background: str,
) -> list[list[tuple[str, tuple[int, int, int]]]]:
    if not charset:
        raise ValueError("charset cannot be empty")

    image = _prepare_image(source, width, background)
    pixels = image.load()
    ramp = charset
    rows = []

    for y in range(image.height):
        row = []
        for x in range(image.width):
            rgb = pixels[x, y]
            index = round((1.0 - _luminance(rgb) / 255.0) * (len(ramp) - 1))
            row.append((ramp[index], rgb))
        rows.append(row)

    return rows


def _rows_to_html(rows: list[list[tuple[str, tuple[int, int, int]]]]) -> str:
    lines = []
    for row in rows:
        parts = []
        for char, (red, green, blue) in row:
            parts.append(
                f'<span style="color:#{red:02x}{green:02x}{blue:02x}">'
                f"{html.escape(char)}</span>"
            )
        lines.append("".join(parts))
    return "\n".join(lines)


def _document(\n    body: str, background: str, title: str = "ASCII_Image", wrap_pre: bool = True\n) -> str:
    content = f"<pre>{body}</pre>" if wrap_pre else body\n    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
:root {{ color-scheme: dark; }}
* {{ box-sizing: border-box; }}
body {{
  margin: 0; min-height: 100vh; padding: 24px;
  display: grid; place-items: center;
  background: {background}; color: #ddd;
}}
pre {{
  margin: 0; overflow: auto; max-width: 100%;
  font: 7px/1 "Cascadia Mono", "SFMono-Regular", Consolas, monospace;
  white-space: pre; letter-spacing: 0;
}}
</style>
</head>
<body>{content}</body>
</html>
"""


def image_to_html(
    source: str | Path | Image.Image,
    width: int = 100,
    charset: str = DEFAULT_CHARSET,
    background: str = DEFAULT_BACKGROUND,
) -> str:
    """Convert one image into a self-contained, true-color HTML document."""
    rows = _render_rows(source, width, charset, background)
    return _document(_rows_to_html(rows), background, "ASCII_Image")


def image_to_ansi(
    source: str | Path | Image.Image,
    width: int = 100,
    charset: str = DEFAULT_CHARSET,
    background: str = DEFAULT_BACKGROUND,
) -> str:
    """Convert one image into 24-bit ANSI colored terminal text."""
    rows = _render_rows(source, width, charset, background)
    lines = []
    for row in rows:
        parts = []
        for char, (red, green, blue) in row:
            parts.append(f"\x1b[38;2;{red};{green};{blue}m{char}")
        lines.append("".join(parts) + "\x1b[0m")
    return "\n".join(lines)


def image_to_text(
    source: str | Path | Image.Image,
    width: int = 100,
    charset: str = DEFAULT_CHARSET,
    background: str = DEFAULT_BACKGROUND,
) -> str:
    """Convert one image into plain, uncolored ASCII text."""
    rows = _render_rows(source, width, charset, background)
    return "\n".join("".join(char for char, _ in row) for row in rows)


def video_to_html(
    source: str | Path,
    width: int = 100,
    charset: str = DEFAULT_CHARSET,
    background: str = DEFAULT_BACKGROUND,
    fps: float = 12,
    max_frames: int | None = None,
) -> str:
    """Sample a video and return a self-contained animated HTML document."""
    if fps <= 0:
        raise ValueError("fps must be greater than zero")
    if max_frames is not None and max_frames < 1:
        raise ValueError("max_frames must be at least 1")

    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError(
            'Video support requires OpenCV. Install it with: pip install "ascii-image[video]"'
        ) from exc

    capture = cv2.VideoCapture(str(source))
    if not capture.isOpened():
        raise ValueError(f"Could not open video: {source}")

    source_fps = capture.get(cv2.CAP_PROP_FPS) or fps
    frame_step = max(1, round(source_fps / fps))
    frames: list[str] = []
    frame_index = 0

    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            if frame_index % frame_step == 0:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pil_image = Image.fromarray(rgb)
                rows = _render_rows(pil_image, width, charset, background)
                frames.append(_rows_to_html(rows))
                if max_frames is not None and len(frames) >= max_frames:
                    break
            frame_index += 1
    finally:
        capture.release()

    if not frames:
        raise ValueError(f"No frames could be decoded from video: {source}")

    frame_markup = "".join(
        f'<pre class="frame{" active" if index == 0 else ""}">{frame}</pre>'
        for index, frame in enumerate(frames)
    )
    interval_ms = round(1000 / fps)
    script = f"""
<script>
(() => {{
  const frames = [...document.querySelectorAll('.frame')];
  let current = 0;
  if (frames.length < 2) return;
  window.setInterval(() => {{
    frames[current].classList.remove('active');
    current = (current + 1) % frames.length;
    frames[current].classList.add('active');
  }}, {interval_ms});
}})();
</script>
"""
    body = (
        '<main class="animation">'
        + frame_markup
        + "</main>"
        + script
    )
    document = _document(body, background, "ASCII_Image — Video", wrap_pre=False)
    document = document.replace(
        "pre {",
        ".animation { position: relative; display: grid; }\n"
        ".animation .frame { grid-area: 1 / 1; visibility: hidden; }\n"
        ".animation .frame.active { visibility: visible; }\npre {",
    )
    return document
