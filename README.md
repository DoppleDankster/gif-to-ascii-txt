# Gif to Ascii Frame

Convert a GIF into per-frame ASCII `.txt` files with ANSI truecolor and
automatic cropping to a shared bounding box across all frames.

## Install

This project uses [`uv`](https://docs.astral.sh/uv/). Clone the repo, then sync
the dependencies (creates a `.venv` and installs from `uv.lock`):

```bash
uv sync
```

Requires Python >= 3.14 (`uv` will fetch it automatically if needed).

## Usage

The CLI is powered by [Google Fire](https://github.com/google/python-fire).

```bash
uv run main.py --gif_path=./stuff.gif --out_dir=./output-dir --width=100
```

Frames are written to the output directory as `frame_0000.txt`,
`frame_0001.txt`, …

### Flags

| Flag                | Short | Type  | Default    | Description                                                       |
| ------------------- | ----- | ----- | ---------- | ----------------------------------------------------------------- |
| `--gif_path`        |       | `str` | _required_ | Path to the source `.gif` file. Must exist and be a readable GIF. |
| `--out_dir`         | `-o`  | `str` | `frames`   | Directory where `frame_XXXX.txt` files are written (created if missing). |
| `--width`           | `-w`  | `int` | `80`       | Output width in characters. Must be a positive integer.          |

## Documentation

![alt text](https://media1.tenor.com/m/-7035DtSqi8AAAAC/stop.gif)

```bash
uv run main.py -- --help
```
