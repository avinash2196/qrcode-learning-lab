"""
QR Code Generator Module
========================

Purpose:
    Encapsulates QR code generation logic in a reusable, configurable class.
    Keeps all generation concerns in one place and completely decoupled from
    I/O or interface code.

System Role:
    This is the core engine of qrcode-learning-lab. It accepts a data string
    and a set of style/quality parameters, and produces an image object that
    callers can save, display, or stream — without this module ever touching
    the filesystem directly.

Learning Notes:
    A QR code is a 2D matrix barcode consisting of three structural layers:
      1. Finder patterns  — the three corner squares that let scanners locate
                            and orient the code regardless of rotation.
      2. Data modules     — the black/white cells that carry the encoded payload
                            using Reed-Solomon error-correcting codes.
      3. Format/version   — metadata about the error correction level used and
                            the size (version) of the matrix.

    Error correction allows a QR code to remain scannable even when part of
    it is obscured (e.g. a logo placed over the centre).

Design Notes:
    - Configuration is accepted at construction time, not inside generate().
      This follows the "configure once, use many times" pattern — useful when
      producing a batch of codes that share the same style.
    - Returning an image object (rather than saving to disk) keeps this class
      free of I/O side effects, making it straightforward to test and reuse
      across CLI, web API, or GUI frontends without modification.
    - A module-level convenience function is also provided for callers that
      only need a single generate-and-save call.
"""

import enum
import qrcode
from qrcode import constants as qr_constants


class ErrorCorrection(enum.Enum):
    """
    Reed-Solomon error correction levels for QR codes.

    Higher levels allow the code to remain scannable even when partially
    obscured or damaged, at the cost of reduced data capacity per version.

    Levels:
        L — ~7%  of codewords can be restored  (maximum data capacity)
        M — ~15% of codewords can be restored  (balanced; library default)
        Q — ~25% of codewords can be restored  (good for printed materials)
        H — ~30% of codewords can be restored  (maximum resilience)
    """

    L = qr_constants.ERROR_CORRECT_L
    M = qr_constants.ERROR_CORRECT_M
    Q = qr_constants.ERROR_CORRECT_Q
    H = qr_constants.ERROR_CORRECT_H


class QRCodeGenerator:
    """
    High-level interface for generating QR code images.

    Purpose:
        Wraps the `qrcode` library with sensible defaults and a clean,
        predictable API that is easy to test and extend.

    System Role:
        The sole logic component of this project. It sits between the
        caller (CLI, web handler, test) and the underlying `qrcode` /
        Pillow libraries.

    Learning Notes:
        QR version controls the matrix dimensions:
          - Version 1  → 21 × 21 modules  (~17 characters at level L)
          - Version 40 → 177 × 177 modules (~4,296 characters at level L)
        Setting version=None and fit=True lets the library automatically
        pick the smallest version that can hold the supplied data.

    Design Notes:
        Trade-off — sync vs async:
            Generation is CPU-bound and completes in milliseconds for
            typical payloads. Async would add complexity with no real
            benefit at this scale. For a high-throughput web service
            generating thousands of codes per second, offloading to a
            worker pool would be the right next step.

        Trade-off — coupled image format:
            The library produces a PNG-oriented PilImage by default.
            Returning the raw image object (rather than bytes or a path)
            gives callers full flexibility: save as PNG, convert to JPEG,
            resize, watermark, etc.
    """

    def __init__(
        self,
        error_correction: ErrorCorrection = ErrorCorrection.M,
        box_size: int = 10,
        border: int = 4,
        fill_color: str = "black",
        back_color: str = "white",
    ) -> None:
        """
        Initialise the generator with style and quality settings.

        Args:
            error_correction: Reed-Solomon error correction level.
                              Default M (~15%) suits most use cases.
            box_size:         Pixel width/height of each individual QR module.
                              Increase for higher-resolution output.
            border:           Width of the quiet zone (blank margin) in modules.
                              The QR spec mandates a minimum of 4.
            fill_color:       Foreground (dark module) colour. Any colour name
                              or hex string accepted by Pillow works.
            back_color:       Background (light module) colour.
        """
        self.error_correction = error_correction
        self.box_size = box_size
        self.border = border
        self.fill_color = fill_color
        self.back_color = back_color

    def generate(self, data: str):
        """
        Generate a QR code image for the given data string.

        The method builds the QR matrix in memory and returns a Pillow-
        compatible image object. No files are written.

        Args:
            data: The payload to encode — a URL, plain text, vCard, Wi-Fi
                  credentials, or any string the QR spec supports.

        Returns:
            A ``qrcode.image.pil.PilImage`` instance.  This object exposes
            the standard Pillow Image API: ``.save()``, ``.show()``,
            ``.size``, ``.convert()``, etc.

        Raises:
            ValueError: If ``data`` is empty or contains only whitespace.

        Learning Notes:
            ``fit=True`` instructs the library to start at version 1 and
            increment until all data fits. This is almost always what you
            want — only set a fixed version when you need a specific
            physical size regardless of payload length.
        """
        if not data or not data.strip():
            raise ValueError(
                "Data to encode must not be empty. "
                "Provide a URL, text, or any non-empty string."
            )

        qr = qrcode.QRCode(
            version=None,  # auto-selected when fit=True
            error_correction=self.error_correction.value,
            box_size=self.box_size,
            border=self.border,
        )
        qr.add_data(data)
        qr.make(fit=True)

        return qr.make_image(fill_color=self.fill_color, back_color=self.back_color)

    def save(self, image, path: str) -> None:
        """
        Save a QR code image to disk as a PNG file.

        Args:
            image: The image object returned by :meth:`generate`.
            path:  Destination file path. Using a ``.png`` extension is
                   recommended; Pillow infers the format from the extension.

        Design Notes:
            Separating save() from generate() means callers can inspect,
            resize, or watermark the image before writing it to disk —
            without needing to subclass or monkey-patch this module.
        """
        image.save(path)


def generate_qr_code(data: str, output_path: str, **kwargs) -> None:
    """
    Convenience function: generate and save a QR code in a single call.

    Suitable for simple scripts or one-off usage. For batch generation
    or fine-grained control, use :class:`QRCodeGenerator` directly.

    Args:
        data:        The payload to encode (URL, text, etc.).
        output_path: Destination PNG file path.
        **kwargs:    Forwarded to :class:`QRCodeGenerator` — accepted keys:
                     ``error_correction``, ``box_size``, ``border``,
                     ``fill_color``, ``back_color``.

    Example::

        generate_qr_code("https://github.com", "github_qr.png")
        generate_qr_code(
            "https://example.com",
            "custom.png",
            error_correction=ErrorCorrection.H,
            box_size=15,
        )
    """
    generator = QRCodeGenerator(**kwargs)
    image = generator.generate(data)
    generator.save(image, output_path)
