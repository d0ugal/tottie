"""Tests for tottie.overlay."""

from PIL import Image
from tottie.overlay import (
    apply_corner_char,
    apply_now_playing_overlay,
    render_now_playing_frames,
)


def _black() -> Image.Image:
    return Image.new("RGB", (64, 64), (0, 0, 0))


def test_apply_overlay_returns_image():
    img = _black()
    result = apply_now_playing_overlay(img, "Track", "Artist")
    assert result is img  # modified in place


def test_apply_overlay_empty_strings():
    img = _black()
    result = apply_now_playing_overlay(img, "", "")
    assert result is img


def test_apply_overlay_writes_pixels():
    img = _black()
    apply_now_playing_overlay(img, "A", "")
    # At least one pixel should be white (the glyph)
    pixels = [img.getpixel((x, y)) for x in range(img.width) for y in range(img.height)]
    assert any(p == (255, 255, 255) for p in pixels)


def test_apply_overlay_dim_zero_blacks_background():
    img = Image.new("RGB", (64, 64), (200, 100, 50))
    apply_now_playing_overlay(img, "A", "", dim=0.0)
    # x=1 is in the 1px left border of the background — not a glyph pixel
    assert img.getpixel((1, 2)) == (0, 0, 0)


def test_apply_overlay_dim_one_preserves_background():
    img = Image.new("RGB", (64, 64), (200, 100, 50))
    apply_now_playing_overlay(img, "A", "", dim=1.0)
    # x=1 is in the 1px left border of the background — not a glyph pixel
    assert img.getpixel((1, 2)) == (200, 100, 50)


def test_render_now_playing_frames_dim_forwarded():
    img = Image.new("RGB", (64, 64), (200, 100, 50))
    frames = render_now_playing_frames(img, "A", "", dim=0.0)
    frame, _ = frames[0]
    # x=1 is in the 1px left border of the background — not a glyph pixel
    assert frame.getpixel((1, 2)) == (0, 0, 0)


def test_render_now_playing_frames_single():
    img = _black()
    frames = render_now_playing_frames(img, "Short", "Artist")
    assert len(frames) == 1
    frame, duration = frames[0]
    assert isinstance(frame, Image.Image)
    assert duration == 3000


def test_render_now_playing_frames_paging():
    img = _black()
    # 16 chars > PAGE_CHARS (15), so should produce 2 pages
    frames = render_now_playing_frames(img, "A" * 16, "")
    assert len(frames) == 2


def test_render_now_playing_frames_custom_delay():
    img = _black()
    frames = render_now_playing_frames(img, "Track", "Artist", page_delay=1000)
    _, duration = frames[0]
    assert duration == 1000


def test_apply_overlay_bottom_writes_pixels_near_bottom():
    img = _black()
    apply_now_playing_overlay(img, "A", "", position="bottom")
    # White glyph pixels should appear in the bottom half of the image
    pixels_bottom = [img.getpixel((x, y)) for x in range(64) for y in range(32, 64)]
    assert any(p == (255, 255, 255) for p in pixels_bottom)


def test_apply_overlay_bottom_no_pixels_at_top():
    img = _black()
    apply_now_playing_overlay(img, "A", "", position="bottom")
    # No white pixels in the top half
    pixels_top = [img.getpixel((x, y)) for x in range(64) for y in range(32)]
    assert not any(p == (255, 255, 255) for p in pixels_top)


def test_apply_overlay_top_no_pixels_at_bottom():
    img = _black()
    apply_now_playing_overlay(img, "A", "", position="top")
    # No white pixels in the bottom half
    pixels_bottom = [img.getpixel((x, y)) for x in range(64) for y in range(32, 64)]
    assert not any(p == (255, 255, 255) for p in pixels_bottom)


def test_render_now_playing_frames_position_forwarded():
    img = _black()
    frames = render_now_playing_frames(img, "A", "", position="bottom")
    frame, _ = frames[0]
    pixels_bottom = [frame.getpixel((x, y)) for x in range(64) for y in range(32, 64)]
    assert any(p == (255, 255, 255) for p in pixels_bottom)


def test_apply_corner_char_returns_image():
    img = _black()
    result = apply_corner_char(img, "+")
    assert result is img


def test_apply_corner_char_writes_pixels():
    img = _black()
    apply_corner_char(img, "+")
    pixels = [img.getpixel((x, y)) for x in range(img.width) for y in range(img.height)]
    assert any(p == (255, 255, 255) for p in pixels)


def test_apply_corner_char_minus():
    img = _black()
    result = apply_corner_char(img, "-")
    assert result is img


def test_apply_corner_char_unknown_skips():
    img = _black()
    result = apply_corner_char(img, "~")
    assert result is img
    pixels = [img.getpixel((x, y)) for x in range(img.width) for y in range(img.height)]
    assert not any(p == (255, 255, 255) for p in pixels)


def test_apply_corner_char_empty_skips():
    img = _black()
    result = apply_corner_char(img, "")
    assert result is img


def _overlay(track: str) -> bytes:
    return apply_now_playing_overlay(_black(), track, "").tobytes()


def test_accented_text_uses_plain_letters():
    for text, same in {
        "Beyoncé": "BEYONCE",
        "Björk": "BJORK",
        "Sigur Rós": "SIGUR ROS",
        "Mø": "MO",
        "Don\u2019t": "DON'T",
        "Live \u2013 2020": "LIVE - 2020",
        "Cafe\u0301": "CAFE",
    }.items():
        assert _overlay(text) == _overlay(same), text


def test_common_title_punctuation_is_drawn():
    """Titles such as "Song (feat. Someone)" had gaps for the brackets."""
    for char in "(),#":
        assert _overlay(f"A{char}A") != _overlay("A A"), char


def test_accented_corner_char():
    img = apply_corner_char(_black(), "é")
    assert img.tobytes() == apply_corner_char(_black(), "E").tobytes()
