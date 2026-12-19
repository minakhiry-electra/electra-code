# -*- coding: utf-8 -*-
"""The QR code on the "open on your phone" panel.

The encoder is vendored (MIT, see electra/vendor/README.md), so the code is
made on this machine with nothing to install and no internet. The picture is
written here too, in plain PNG, for the same reason: the page must be able to
show a code on a machine that has never been online.
"""

import struct
import zlib

from electra.vendor import qrcodegen

WHITE = b'\xff\xff\xff'
BLACK = b'\x00\x00\x00'


def matrix(text, level='medium'):
    """The modules of a QR code for this text: a list of rows of True/False."""
    ecc = {'low': qrcodegen.QrCode.Ecc.LOW,
           'medium': qrcodegen.QrCode.Ecc.MEDIUM,
           'quartile': qrcodegen.QrCode.Ecc.QUARTILE,
           'high': qrcodegen.QrCode.Ecc.HIGH}[level]
    code = qrcodegen.QrCode.encode_text(text, ecc)
    size = code.get_size()
    return [[code.get_module(x, y) for x in range(size)] for y in range(size)]


def _chunk(kind, payload):
    body = kind + payload
    return (struct.pack('>I', len(payload)) + body +
            struct.pack('>I', zlib.crc32(body) & 0xffffffff))


def png_bytes(grid, scale=8, border=4):
    """A PNG of the code: black on white, a quiet zone round it, no library."""
    size = len(grid)
    side = (size + border * 2) * scale
    raw = bytearray()
    for row in range(side):
        raw.append(0)                      # filter: none
        y = row // scale - border
        inside_y = 0 <= y < size
        for col in range(side):
            x = col // scale - border
            dark = inside_y and 0 <= x < size and grid[y][x]
            raw.extend(BLACK if dark else WHITE)
    header = struct.pack('>IIBBBBB', side, side, 8, 2, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' +
            _chunk(b'IHDR', header) +
            _chunk(b'IDAT', zlib.compress(bytes(raw), 9)) +
            _chunk(b'IEND', b''))


def svg_text(grid, scale=8, border=4):
    """The same code as SVG, for a page that would rather not carry a bitmap."""
    size = len(grid)
    side = (size + border * 2) * scale
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
             'viewBox="0 0 %d %d" shape-rendering="crispEdges">'
             % (side, side, side, side),
             '<rect width="%d" height="%d" fill="#ffffff"/>' % (side, side)]
    for y, row in enumerate(grid):
        for x, dark in enumerate(row):
            if dark:
                parts.append('<rect x="%d" y="%d" width="%d" height="%d"/>'
                             % ((x + border) * scale, (y + border) * scale,
                                scale, scale))
    parts.append('</svg>')
    return ''.join(parts)
