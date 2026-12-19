# -*- coding: utf-8 -*-
"""A second sample document, written by us, with one clause per system.

It exists so the system classifier, ELECTRA AI and the comparison have
something with a fire pump, a generator, a transformer, a luminaire and an
air conditioning unit in it, without anyone needing a real code.
"""

try:
    import pymupdf
except ImportError:                                    # pragma: no cover
    import fitz as pymupdf

BANNER = 'SAMPLE DATA - not a real code, written for testing only'

PAGES = [
    ('11-1', [
        ('Section 695.6 Fire Pump Power Sources', 14),
        ('The fire pump shall be supplied from a dedicated source and the', 11),
        ('fire pump controller shall be labelled as such.', 11),
    ]),
    ('11-2', [
        ('Article 700 Emergency Generator Room', 14),
        ('The standby generator shall start within ten seconds of loss of', 11),
        ('normal supply. The generator room shall have working clearance.', 11),
    ]),
    ('11-3', [
        ('Section 450.9 Transformer Ventilation', 14),
        ('Dry-type transformer ventilation openings shall be sized for the', 11),
        ('heat loss of the transformer.', 11),
    ]),
    ('11-4', [
        ('Section 700.16 Emergency Lighting', 14),
        ('Every luminaire on the emergency circuit shall be marked and shall', 11),
        ('be tested monthly. NOTE: see the test log in Annex A.', 11),
    ]),
    ('11-5', [
        ('Section 440.6 Air Conditioning Circuit', 14),
        ('The air conditioning unit shall be served by a dedicated circuit', 11),
        ('and a disconnecting means within sight.', 11),
    ]),
]


def build(path):
    document = pymupdf.open()
    for label, lines in PAGES:
        page = document.new_page(width=595, height=842)
        page.insert_text((40, 40), BANNER, fontsize=9, color=(0.7, 0, 0))
        y = 80
        for text, size in lines:
            page.insert_text((40, y), text, fontsize=size)
            y += size + 8
        page.insert_text((520, 800), label, fontsize=9)
    document.save(path)
    document.close()
    return path


if __name__ == '__main__':
    import sys
    print(build(sys.argv[1] if len(sys.argv) > 1 else 'systems-sample.pdf'))
