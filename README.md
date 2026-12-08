# ASCII_Image

Turn images and videos into **colored ASCII art**.

ASCII_Image is a local-first converter: image pixels become character density, while their original colors are preserved per character. No cloud API, upload, or account required.

## Features

- Images: PNG, JPEG, WEBP, BMP, TIFF, and other formats supported by Pillow.
- Videos: common formats supported by OpenCV; sampled and rendered as an animated HTML document.
- True-color HTML output, ANSI terminal output, and plain text output.
- Adjustable output width, character ramp, background, and sampling FPS.
- Corrects for the aspect ratio of monospace terminal characters.
- A small Python API for using the renderer in other projects.

## Browser studio

A graphical, local-only interface is included in `web/`. It supports drag-and-drop image/video input, live color ASCII preview, adjustable character density, and HTML/TXT export. Video can be previewed and exported as a self-contained animated HTML file (up to 300 sampled frames).

Run it locally:

```bash
python -m http.server 8000 --directory web
```

Then open [http://localhost:8000](http://localhost:8000). Your files are processed in the browser and are never uploaded.

## Quick start

Python 3.10+

```bash
python -m venv .venv
# Windows
.\\.venv\\Scripts\\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -e .
```

Convert an image to a self-contained HTML file:

```bash
ascii-image photo.jpg -o photo.html --width 120
```

Print colored ASCII directly in a terminal:

```bash
ascii-image photo.jpg --format ansi --width 100
```

Convert a video to an animated HTML file:

```bash
pip install -e ".[video]"
ascii-image clip.mp4 -o clip.html --fps 12 --width 100
```

The video exporter samples frames at the requested FPS and embeds them in the output HTML. Large videos can produce large HTML files; use `--fps`, `--max-frames`, or a smaller `--width` to control output size.

## Options

```text
ascii-image INPUT [OPTIONS]

-o, --output PATH       Output file. If omitted, output goes to stdout.
--format FORMAT         auto, html, ansi, or txt (default: auto)
--width N               Character columns (default: 100)
--charset CHARS         Dark-to-light character ramp
--fps N                 Video sampling rate (default: 12)
--max-frames N          Maximum sampled video frames
--background COLOR      Background color, e.g. #000000 or #ffffff
```

The character ramp is ordered from **darkest to brightest**. For example, `@%#*+=-:. ` uses dense characters for dark areas and sparse characters for highlights.

## Python API

```python
from ascii_image import image_to_html

html = image_to_html("photo.jpg", width=120)
with open("photo.html", "w", encoding="utf-8") as file:
    file.write(html)
```

## Development

```bash
pip install -e ".[dev]"
pytest
```

## License

MIT
