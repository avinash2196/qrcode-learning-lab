> This repository is intended for learning, experimentation, and reference purposes. It is not designed as a production-grade system.

# qrcode-learning-lab

A hands-on Python project for generating QR codes — structured to demonstrate clean architecture, testable code, and real-world engineering thinking.

---

## Overview

This project takes any string payload — a URL, Wi-Fi credentials, plain text, or contact card — and generates a QR code PNG using the `qrcode` and `Pillow` libraries.

It is structured as a learning reference: every design decision is intentional and documented, making it easy to understand *why* the code is written the way it is, not just *what* it does.

**Why this matters in real-world systems:**  
QR codes are a ubiquitous data-transfer mechanism used in payments, ticketing, authentication (TOTP), logistics, and marketing. Understanding how they're generated programmatically — and how to wrap that logic in a clean, testable module — is a direct foundation for integrating QR generation into backend services, mobile apps, or batch processing pipelines.

---

## Real-World Context

| Domain | Use Case |
|---|---|
| Payments | Payment links (UPI, PayNow, WeChat Pay) encoded as QR codes |
| Authentication | TOTP secret URLs encoded for authenticator apps |
| Logistics | Package tracking IDs encoded on shipping labels |
| Events | Ticket validation via QR scan at entry gates |
| Wi-Fi | Network credentials encoded so guests can connect without typing |
| Marketing | URLs on print materials that link to landing pages |

---

## What This Repo Demonstrates

- **Module design** — core logic isolated in `src/generator.py`, completely decoupled from I/O
- **Clean CLI design** — thin `main.py` that only parses arguments and delegates
- **Enum usage** — typed, self-documenting configuration via `ErrorCorrection` enum
- **Testable code** — functions with no hidden side effects, making unit testing straightforward
- **Integration testing** — full generate → save → reload cycle verified against real PNG files
- **Pytest fixtures** — `tmp_path`, `monkeypatch`, parameterisation
- **Documentation comments** — purpose, system role, learning notes, and design notes on every public component

---

## Architecture / Component Flow

```
┌─────────────────────────────────────────────────────────┐
│                     Caller layer                        │
│                                                         │
│   main.py (CLI)       tests/test_generator.py           │
│   └─ parse_args()     └─ pytest fixtures                │
└────────────────────┬────────────────────────────────────┘
                     │  calls
                     ▼
┌─────────────────────────────────────────────────────────┐
│                  src/generator.py                       │
│                                                         │
│   ErrorCorrection (Enum)                                │
│   QRCodeGenerator                                       │
│     ├─ __init__(error_correction, box_size, ...)        │
│     ├─ generate(data: str) → PilImage                   │
│     └─ save(image, path: str) → None                    │
│                                                         │
│   generate_qr_code(data, output_path, **kwargs)         │
└────────────────────┬────────────────────────────────────┘
                     │  delegates to
                     ▼
┌─────────────────────────────────────────────────────────┐
│                Third-party libraries                    │
│                                                         │
│   qrcode   — builds Reed-Solomon QR matrix              │
│   Pillow   — renders matrix to PNG image                │
└─────────────────────────────────────────────────────────┘
```

**Step-by-step flow:**

1. The caller (CLI or test) constructs a `QRCodeGenerator` with desired settings.
2. `generate(data)` validates the input, creates a `qrcode.QRCode` matrix, and returns a `PilImage`.
3. `save(image, path)` writes the image to disk as a PNG — no other side effects.
4. The qrcode library handles Reed-Solomon encoding; Pillow handles pixel rendering.

---

## Tech Stack

| Tool | Role |
|---|---|
| Python 3.9+ | Language |
| [qrcode](https://github.com/lincolnloop/python-qrcode) | QR matrix generation + Reed-Solomon encoding |
| [Pillow](https://python-pillow.org/) | Image rendering and file I/O |
| pytest | Test runner |

---

## Project Structure

```
qrcode-learning-lab/
├── examples/
│   └── basic_usage.py       # Original single-file script (pre-refactor reference)
├── src/
│   ├── __init__.py          # Public API surface
│   └── generator.py         # Core logic: QRCodeGenerator class + convenience fn
├── tests/
│   ├── __init__.py
│   └── test_generator.py    # Unit + integration tests (28 test cases)
├── main.py                  # CLI entry point
├── requirements.txt         # Python dependencies
├── pytest.ini               # Test runner configuration
├── LICENSE                  # MIT License
└── README.md
```

---

## How to Run Locally

**Prerequisites:** Python 3.9 or later.

```bash
# 1. Clone and enter the project
git clone https://github.com/<your-username>/qrcode-learning-lab.git
cd qrcode-learning-lab

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Generate a QR code
python main.py --data "https://github.com"
```

This writes `qr_code.png` to the current directory.

<details>
<summary>Advanced options</summary>

```bash
# Custom output path
python main.py --data "https://example.com" --output my_qr.png

# Higher error correction (good for print with logos)
python main.py --data "https://example.com" --error-correction H

# Custom size and colours
python main.py --data "Hello!" --box-size 15 --fill-color navy --back-color lightyellow

# Wi-Fi credentials
python main.py --data "WIFI:S:MyNetwork;T:WPA;P:secret;;" --output wifi.png

# All flags
python main.py --help
```

</details>

---

## How to Run Tests

```bash
pytest
```

To see detailed output:

```bash
pytest -v
```

To run a specific test class:

```bash
pytest tests/test_generator.py::TestSaveAndReload -v
```

Expected output: **28 tests, 0 failures.**

---

## Example Usage

### From the CLI

```bash
$ python main.py --data "https://github.com/features/copilot"
QR code saved to 'qr_code.png'

$ python main.py --data "Hello, World!" --output hello.png --error-correction H
QR code saved to 'hello.png'
```

### From Python code

```python
from src.generator import QRCodeGenerator, ErrorCorrection, generate_qr_code

# Simple one-liner
generate_qr_code("https://example.com", "output.png")

# Fine-grained control
gen = QRCodeGenerator(
    error_correction=ErrorCorrection.H,
    box_size=12,
    fill_color="darkblue",
    back_color="white",
)
image = gen.generate("https://example.com")
gen.save(image, "custom.png")

# Batch generation — reuse the same generator instance
urls = ["https://site-a.com", "https://site-b.com", "https://site-c.com"]
for i, url in enumerate(urls):
    gen.save(gen.generate(url), f"qr_{i}.png")
```

---

## Learning Outcomes

After studying and running this project you will understand:

- How QR codes encode data using Reed-Solomon error-correcting codes
- How error correction level, box size, and version interact to determine image size
- How to separate logic from I/O to make code independently testable
- How to write pytest unit and integration tests including file I/O edge cases
- How to design a CLI with `argparse` and keep `main.py` thin
- How to use Python enums for typed, self-documenting configuration
- How to handle platform-specific issues (e.g. Windows file handle locks in tests)

---

## Limitations

This project is intentionally simplified for learning:

- **Not production-ready** — no input sanitisation beyond empty-string checks, no rate limiting, no authentication.
- **Single-threaded** — generation is synchronous. A high-volume service would need a worker pool or async offloading.
- **PNG only** — the CLI and tests only produce PNG files. Other formats (SVG, JPEG) are supported by the `qrcode` library but are not wired up here.
- **No web interface** — this is a Python library/CLI only; building a REST API or web UI on top of it is a suggested extension exercise.
- **Colour validation** — invalid colour strings are passed directly to Pillow, which raises its own error rather than a clean user-facing message.

---

## Future Improvements

- Add an HTTP API endpoint (Flask or FastAPI) that accepts a POST body and returns an inline PNG
- Support SVG output for scalable vector QR codes
- Add a `--format` flag (`png`, `svg`) to the CLI
- Support bulk generation from a CSV or JSON input file
- Add image-level validation (verify the generated QR can actually be decoded)

---

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
