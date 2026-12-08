# ASCII_Image

Turn images and videos into **colored ASCII art**.

A local-first Python application with a native desktop interface. Pixels become character density while their original colors are preserved. No browser, local web server, cloud API, or upload.

## Desktop application

Python 3.10+ and Tkinter are required. Tkinter is included with most standard Python installations.

```bash
python -m venv .venv
# Windows
.\.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -e ".[video]"
ascii-image-gui
```

Or launch with `python -m ascii_image.gui`.

The desktop app supports:
- Open image and video files from the native file picker
- Live colored ASCII preview with adjustable width, character ramp and background
- Video playback with adjustable preview FPS
- Export colored ANSI text, plain text, rendered PNG, and animated GIF (up to 300 sampled frames)

## Command line

Convert an image to true-color ANSI text:

```bash
ascii-image photo.jpg --format ansi --width 100
```

Convert to plain text:

```bash
ascii-image photo.jpg --format txt --width 100
```

Video support requires `pip install -e ".[video]"`.

## Python API

```python
from ascii_image import image_to_ansi, image_to_text

ansi = image_to_ansi("photo.jpg", width=120)
plain = image_to_text("photo.jpg", width=120)
```

## Development

```bash
pip install -e ".[dev]"
pytest
```

## License

MIT
