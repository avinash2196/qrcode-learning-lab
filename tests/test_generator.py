"""
tests/test_generator.py — Unit and integration tests for src/generator.py
==========================================================================

Test strategy:
    - Unit tests validate individual methods of QRCodeGenerator in isolation.
    - Integration tests verify that the full generate → save → reload cycle
      produces a valid, correctly-sized PNG file.
    - Edge-case tests confirm that invalid inputs raise the expected errors.

Key design choices in the tests themselves:
    - tmp_path (pytest built-in fixture) is used for all file I/O to avoid
      polluting the project root and to ensure cleanup after each test.
    - Image files are opened with a context manager ('with Image.open()')
      to guarantee the file handle is released before pytest's tmp_path
      cleanup runs — critical on Windows where open handles block deletion.
    - The image type check uses duck-typing (hasattr) rather than isinstance
      because qrcode.make_image() returns a PilImage wrapper, not a bare
      PIL.Image.Image, so a strict isinstance check would fail.
"""

import pytest
from pathlib import Path
from PIL import Image

from src.generator import ErrorCorrection, QRCodeGenerator, generate_qr_code


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def generator() -> QRCodeGenerator:
    """Default QRCodeGenerator instance reused across tests."""
    return QRCodeGenerator()


# ---------------------------------------------------------------------------
# Unit tests — QRCodeGenerator.generate()
# ---------------------------------------------------------------------------

class TestGenerate:
    def test_returns_image_like_object(self, generator):
        """generate() must return an object with a .save() method."""
        img = generator.generate("https://example.com")
        assert hasattr(img, "save"), (
            "Expected generate() to return a Pillow-compatible image object."
        )

    def test_empty_string_raises_value_error(self, generator):
        """Empty data must raise ValueError before any QR matrix is built."""
        with pytest.raises(ValueError, match="must not be empty"):
            generator.generate("")

    def test_whitespace_only_raises_value_error(self, generator):
        """Whitespace-only input must be treated as empty."""
        with pytest.raises(ValueError):
            generator.generate("   ")

    def test_url_payload(self, generator):
        """URLs are the most common QR payload — must generate without error."""
        img = generator.generate("https://github.com/features/copilot")
        assert img is not None

    def test_plain_text_payload(self, generator):
        img = generator.generate("Hello, QR World!")
        assert img is not None

    def test_long_payload(self, generator):
        """A long string should auto-select a higher QR version without raising."""
        long_data = "A" * 500
        img = generator.generate(long_data)
        assert img is not None

    def test_special_characters(self, generator):
        """Non-ASCII and special characters must be handled by the library."""
        img = generator.generate("こんにちは — Hello — مرحبا")
        assert img is not None


# ---------------------------------------------------------------------------
# Unit tests — QRCodeGenerator configuration
# ---------------------------------------------------------------------------

class TestConfiguration:
    def test_default_error_correction_is_m(self):
        gen = QRCodeGenerator()
        assert gen.error_correction == ErrorCorrection.M

    def test_custom_error_correction(self):
        gen = QRCodeGenerator(error_correction=ErrorCorrection.H)
        assert gen.error_correction == ErrorCorrection.H

    def test_all_error_correction_levels_generate(self):
        """Every ErrorCorrection level must produce a valid image."""
        for level in ErrorCorrection:
            gen = QRCodeGenerator(error_correction=level)
            img = gen.generate("https://example.com")
            assert hasattr(img, "save"), f"Failed for level {level}"

    def test_custom_fill_and_back_color(self):
        gen = QRCodeGenerator(fill_color="blue", back_color="yellow")
        img = gen.generate("color test")
        assert img is not None

    def test_large_box_size(self):
        gen = QRCodeGenerator(box_size=30)
        img = gen.generate("big QR")
        assert img is not None

    def test_minimum_border(self):
        """border=0 is technically allowed by the library (though not by spec)."""
        gen = QRCodeGenerator(border=0)
        img = gen.generate("no border")
        assert img is not None


# ---------------------------------------------------------------------------
# Integration tests — generate → save → reload cycle
# ---------------------------------------------------------------------------

class TestSaveAndReload:
    def test_save_creates_file(self, generator, tmp_path):
        img = generator.generate("https://example.com")
        out = tmp_path / "qr.png"
        generator.save(img, str(out))
        assert out.exists()

    def test_saved_file_is_valid_png(self, generator, tmp_path):
        img = generator.generate("https://example.com")
        out = tmp_path / "qr.png"
        generator.save(img, str(out))

        with Image.open(str(out)) as loaded:
            assert loaded.format == "PNG"

    def test_saved_image_has_nonzero_dimensions(self, generator, tmp_path):
        img = generator.generate("https://example.com")
        out = tmp_path / "qr.png"
        generator.save(img, str(out))

        with Image.open(str(out)) as loaded:
            width, height = loaded.size
            assert width > 0
            assert height > 0

    def test_larger_box_size_produces_larger_image(self, tmp_path):
        """A larger box_size must result in a wider/taller output image."""
        small_gen = QRCodeGenerator(box_size=5)
        large_gen = QRCodeGenerator(box_size=20)

        small_img = small_gen.generate("same data")
        large_img = large_gen.generate("same data")

        small_path = tmp_path / "small.png"
        large_path = tmp_path / "large.png"
        small_gen.save(small_img, str(small_path))
        large_gen.save(large_img, str(large_path))

        with Image.open(str(small_path)) as s, Image.open(str(large_path)) as l:
            assert l.width > s.width, (
                "Larger box_size should produce a wider image."
            )

    def test_different_data_produces_different_bytes(self, generator, tmp_path):
        """Two distinct payloads must produce binary-distinct PNG files."""
        img1 = generator.generate("https://example.com")
        img2 = generator.generate("https://different-site.org")

        path1 = tmp_path / "qr1.png"
        path2 = tmp_path / "qr2.png"
        generator.save(img1, str(path1))
        generator.save(img2, str(path2))

        assert path1.read_bytes() != path2.read_bytes()

    def test_same_data_produces_identical_bytes(self, tmp_path):
        """Identical configuration and data must produce byte-identical output."""
        gen1 = QRCodeGenerator()
        gen2 = QRCodeGenerator()

        path1 = tmp_path / "a.png"
        path2 = tmp_path / "b.png"
        gen1.save(gen1.generate("reproducible"), str(path1))
        gen2.save(gen2.generate("reproducible"), str(path2))

        assert path1.read_bytes() == path2.read_bytes()

    def test_higher_error_correction_produces_larger_or_equal_image(self, tmp_path):
        """
        H-level error correction must produce an image at least as large as
        L-level for the same data (more correction → more modules needed).
        """
        gen_l = QRCodeGenerator(error_correction=ErrorCorrection.L)
        gen_h = QRCodeGenerator(error_correction=ErrorCorrection.H)

        path_l = tmp_path / "l.png"
        path_h = tmp_path / "h.png"
        gen_l.save(gen_l.generate("https://example.com"), str(path_l))
        gen_h.save(gen_h.generate("https://example.com"), str(path_h))

        with Image.open(str(path_l)) as img_l, Image.open(str(path_h)) as img_h:
            assert img_h.width >= img_l.width


# ---------------------------------------------------------------------------
# Integration tests — convenience function
# ---------------------------------------------------------------------------

class TestConvenienceFunction:
    def test_generates_and_saves_file(self, tmp_path):
        out = tmp_path / "convenience.png"
        generate_qr_code("https://example.com", str(out))
        assert out.exists()

    def test_accepts_kwargs(self, tmp_path):
        out = tmp_path / "custom.png"
        generate_qr_code(
            "https://example.com",
            str(out),
            error_correction=ErrorCorrection.Q,
            box_size=8,
            fill_color="navy",
            back_color="lightyellow",
        )
        assert out.exists()

    def test_empty_data_raises_value_error(self, tmp_path):
        with pytest.raises(ValueError):
            generate_qr_code("", str(tmp_path / "should_not_exist.png"))


# ---------------------------------------------------------------------------
# Integration tests — CLI (main.py)
# ---------------------------------------------------------------------------

class TestCLI:
    """Tests for the main.py argument parser and entry point."""

    def test_cli_generates_file(self, tmp_path):
        from main import main
        out = tmp_path / "cli_output.png"
        main(["--data", "https://github.com", "--output", str(out)])
        assert out.exists()

    def test_cli_default_output_name(self, tmp_path, monkeypatch):
        """When --output is omitted the default filename qr_code.png is used."""
        monkeypatch.chdir(tmp_path)
        from main import main
        main(["--data", "https://example.com"])
        assert (tmp_path / "qr_code.png").exists()

    def test_cli_error_correction_flag(self, tmp_path):
        from main import main
        out = tmp_path / "high_ec.png"
        main(["--data", "test", "--output", str(out), "--error-correction", "H"])
        assert out.exists()

    def test_cli_empty_data_exits_with_code_1(self, tmp_path):
        from main import main
        out = tmp_path / "never.png"
        with pytest.raises(SystemExit) as exc_info:
            main(["--data", "", "--output", str(out)])
        assert exc_info.value.code == 1

    def test_cli_custom_colors(self, tmp_path):
        from main import main
        out = tmp_path / "colored.png"
        main([
            "--data", "color test",
            "--output", str(out),
            "--fill-color", "darkblue",
            "--back-color", "lightyellow",
        ])
        assert out.exists()
