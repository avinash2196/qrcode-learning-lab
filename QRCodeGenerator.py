import qrcode

# URL to be encoded in the QR code
url = "https://www.example.com"

# Generate QR code
qr = qrcode.QRCode(
    version=1,  # controls the size of the QR code
    error_correction=qrcode.constants.ERROR_CORRECT_L,  # error correction level
    box_size=10,  # size of each box in the QR code
    border=4,  # border (in boxes)
)

qr.add_data(url)
qr.make(fit=True)

# Create image
img = qr.make_image(fill_color="black", back_color="white")

# Save the image
img.save("url_qr_code.png")

print("QR code generated and saved as 'url_qr_code.png'")
