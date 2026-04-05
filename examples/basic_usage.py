"""
examples/basic_usage.py — Original single-file approach
========================================================

This is the starting point this project was refactored from.
It shows the minimal raw API needed to generate a QR code with
the `qrcode` library — no classes, no CLI, no tests.

Compare it with src/generator.py to see how the same logic
is structured once separation of concerns, testability, and
configurability are introduced.

Run:
    python examples/basic_usage.py
"""

import qrcode

url = "https://www.example.com"

qr = qrcode.QRCode(
    version=1,
    error_correction=qrcode.constants.ERROR_CORRECT_L,
    box_size=10,
    border=4,
)

qr.add_data(url)
qr.make(fit=True)

img = qr.make_image(fill_color="black", back_color="white")
img.save("url_qr_code.png")

print("QR code saved as 'url_qr_code.png'")
