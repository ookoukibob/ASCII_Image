from PIL import Image

from ascii_image import image_to_ansi, image_to_html, image_to_text


def sample_image():
    image = Image.new("RGB", (4, 2))
    image.putpixel((0, 0), (0, 0, 0))
    image.putpixel((1, 0), (80, 20, 20))
    image.putpixel((2, 0), (180, 100, 20))
    image.putpixel((3, 0), (255, 255, 255))
    image.putpixel((0, 1), (20, 40, 80))
    image.putpixel((1, 1), (80, 120, 160))
    image.putpixel((2, 1), (160, 180, 200))
    image.putpixel((3, 1), (240, 240, 240))
    return image


def test_text_output_has_expected_dimensions():
    result = image_to_text(sample_image(), width=8, charset="@ ")
    rows = result.splitlines()
    assert len(rows) == 2
    assert all(len(row) == 8 for row in rows)


def test_html_is_self_contained_and_keeps_pixel_colors():
    result = image_to_html(sample_image(), width=8)
    assert result.startswith("<!doctype html>")
    import re
\n    colors = re.findall(r"color:#([0-9a-f]{6})", result)
    assert len(set(colors)) >= 4
    assert "<pre>" in result


def test_ansi_uses_true_color_escape_sequences():
    result = image_to_ansi(sample_image(), width=4)
    assert "\x1b[38;2;" in result
    assert result.endswith("\x1b[0m")


def test_empty_charset_is_rejected():
    import pytest

    with pytest.raises(ValueError, match="charset"):
        image_to_text(sample_image(), charset="")
