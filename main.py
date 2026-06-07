#!/usr/bin/env python3
"""gif2ascii.py — convert a GIF to per-frame ASCII .txt files with ANSI truecolor + cropping"""

import re
from pathlib import Path

import fire
from PIL import Image, ImageSequence

CHARS = "ﾊﾐﾋｰｳｼﾅﾓﾆｻﾜﾂｵﾘｱﾎﾃﾏｹﾒｴｶｷﾑﾕﾗｾﾈｽﾀﾇﾍ@%#*+=-:. "
ANSI_ESCAPE = re.compile(r"\033\[[0-9;]*m")


def pixel_to_char(lum: int) -> str:
    return CHARS[int(lum / 255 * (len(CHARS) - 1))]


def colorize(char: str, r: int, g: int, b: int) -> str:
    return f"\033[38;2;{r};{g};{b}m{char}\033[0m"


def is_blank_row(row: str) -> bool:
    """Strip ANSI codes and check if only whitespace remains."""
    return ANSI_ESCAPE.sub("", row).strip() == ""


def is_blank_col(lines: list[str], col: int) -> bool:
    """Check if a column index is blank across all lines."""
    for line in lines:
        # Extract visible chars only, indexed by position
        chars = ANSI_ESCAPE.sub("", line)
        if col < len(chars) and chars[col] not in (" ", ""):
            return False
    return True


def crop_frame(frame_text: str) -> str:
    """Remove leading/trailing blank rows and columns."""
    lines = frame_text.split("\n")

    # Strip blank rows top and bottom
    top = next((i for i, l in enumerate(lines) if not is_blank_row(l)), 0)
    bottom = next((i for i, l in enumerate(
        reversed(lines)) if not is_blank_row(l)), 0)
    lines = lines[top: len(lines) - bottom if bottom else len(lines)]

    if not lines:
        return frame_text

    # Find content width boundaries via stripped versions
    stripped = [ANSI_ESCAPE.sub("", line) for line in lines]
    max_width = max(len(line) for line in stripped)

    left = max_width
    right = 0
    for s in stripped:
        first = next((i for i, c in enumerate(s) if c != " "), None)
        last = next((i for i, c in enumerate(reversed(s)) if c != " "), None)
        if first is not None:
            left = min(left, first)
            right = max(right, len(s) - (last or 0))

    if left >= right:
        return "\n".join(lines)

    # Slice ANSI-aware: rebuild each line by walking escape sequences
    cropped = []
    for line in lines:
        cropped.append(_ansi_slice(line, left, right))

    return "\n".join(cropped)


def _ansi_slice(line: str, start: int, end: int) -> str:
    """Slice an ANSI-colored string by visible character positions."""
    result = []
    visible_pos = 0
    i = 0

    while i < len(line):
        # Check for escape sequence
        m = ANSI_ESCAPE.match(line, i)
        if m:
            seq = m.group(0)
            if visible_pos >= start and visible_pos < end:
                result.append(seq)
            elif seq == "\033[0m" and result:
                # Always emit resets to avoid color bleed
                result.append(seq)
            i += len(seq)
        else:
            if visible_pos >= start and visible_pos < end:
                result.append(line[i])
            visible_pos += 1
            i += 1
            if visible_pos >= end:
                break

    # Ensure we close any open color at end of line
    if result and result[-1] != "\033[0m":
        result.append("\033[0m")

    return "".join(result)


def frame_to_ascii(frame: Image.Image, width: int = 80) -> str:
    orig_w, orig_h = frame.size
    height = int(orig_h / orig_w * width * 0.45)

    rgb_frame = frame.convert("RGB").resize((width, height))
    gray_frame = frame.convert("L").resize((width, height))

    lines = []
    for y in range(height):
        row = ""
        for x in range(width):
            lum = gray_frame.getpixel((x, y))
            r, g, b = rgb_frame.getpixel((x, y))
            char = pixel_to_char(lum)
            row += colorize(char, r, g, b)
        lines.append(row)
    return "\n".join(lines)


def convert(gif_path: str, out_dir: str = "frames", width: int = 80) -> None:
    """Convert a GIF into per-frame ASCII .txt files with ANSI truecolor.

    Args:
        gif_path: Path to the source .gif file. Must exist and be a readable GIF.
        out_dir: Directory where frame_XXXX.txt files are written (created if missing).
        width: Output width in characters. Must be a positive integer.
    """
    src = Path(gif_path)
    if not src.is_file():
        raise ValueError(f"gif_path does not exist or is not a file: {gif_path}")

    if not isinstance(width, int) or isinstance(width, bool):
        raise ValueError(f"width must be an integer, got: {width!r}")
    if width <= 0:
        raise ValueError(f"width must be a positive integer, got: {width}")

    try:
        gif = Image.open(src)
    except Exception as exc:
        raise ValueError(f"could not open {gif_path} as an image: {exc}") from exc

    if getattr(gif, "format", None) != "GIF":
        raise ValueError(f"expected a GIF, got format: {gif.format!r}")

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    # Pass 1: render all frames and compute global bounds
    raw_frames = []
    global_left = width  # will shrink to the minimum left content edge
    global_top = 9999
    global_right = 0
    global_bottom = 0

    for frame in ImageSequence.Iterator(gif):
        raw = frame_to_ascii(frame, width)
        lines = raw.split("\n")
        stripped = [ANSI_ESCAPE.sub("", line) for line in lines]

        top = next((i for i, l in enumerate(stripped) if l.strip()), 0)
        bottom = next((i for i, l in enumerate(
            reversed(stripped)) if l.strip()), 0)
        bottom_idx = len(lines) - bottom if bottom else len(lines)

        for s in stripped[top:bottom_idx]:
            first = next((i for i, c in enumerate(s) if c != " "), None)
            last = next((i for i, c in enumerate(
                reversed(s)) if c != " "), None)
            if first is not None:
                global_left = min(global_left, first)
                global_right = max(global_right, len(s) - (last or 0))

        global_top = min(global_top, top)
        global_bottom = max(global_bottom, bottom)

        raw_frames.append((raw, lines, stripped))

    # Pass 2: apply the same bounding box to every frame
    for i, (raw, lines, stripped) in enumerate(raw_frames):
        bottom_idx = len(lines) - \
            global_bottom if global_bottom else len(lines)
        cropped_lines = lines[global_top:bottom_idx]

        sliced = [_ansi_slice(line, global_left, global_right)
                  for line in cropped_lines]
        txt = "\n".join(sliced)

        p = out / f"frame_{i:04d}.txt"
        p.write_text(txt, encoding="utf-8")
        print(f"  {p}")


if __name__ == "__main__":
    fire.Fire(convert)
