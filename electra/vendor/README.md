# Vendored code

Nothing here is downloaded at run time. It ships inside the program so the app
works with no internet and nothing extra to install on the engineer's machine.

## qrcodegen.py

- What: a QR Code generator, byte mode, all versions and error-correction
  levels. Used for the "open on your phone" code.
- Author: Project Nayuki.
- Licence: MIT. The full notice is the header of `qrcodegen.py`, unchanged.
- Source: https://github.com/nayuki/QR-Code-generator
  (`python/qrcodegen.py`, fetched 2026-12-19).
- Changes: none. The file is byte-for-byte as published; `electra/qr.py` is
  ours and only calls it.
