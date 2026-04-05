"""
src package — qrcode-learning-lab

Public API surface:
    from src.generator import QRCodeGenerator, ErrorCorrection, generate_qr_code
"""

from src.generator import ErrorCorrection, QRCodeGenerator, generate_qr_code

__all__ = ["QRCodeGenerator", "ErrorCorrection", "generate_qr_code"]
