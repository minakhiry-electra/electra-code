# -*- coding: utf-8 -*-
"""A small sample document, written by us, so the pipeline can be run end to
end without a copyrighted code. Every page says so at the top."""

import os
import sys

try:
    import pymupdf
except ImportError:
    import fitz as pymupdf

BANNER = 'SAMPLE DATA - not a real code, written for testing only'

PAGES = [
    ('70-51', [
        ('Section 210.52 Dwelling Unit Receptacle Outlets', 15),
        ('210.52(A) General. In every kitchen, family room, dining room,', 11),
        ('living room and parlour, receptacle outlets shall be installed so', 11),
        ('that no point along the floor line is more than 1.8 m from an', 11),
        ('outlet. This sample sentence exists to be searched, not to be used.', 11),
        ('', 8),
        ('210.52(C) Countertops. Receptacles serving countertops shall be', 11),
        ('located above the counter and within 600 mm of the counter edge.', 11),
    ]),
    ('70-52', [
        ('Table 310.16 Ampacities of Insulated Conductors', 15),
        ('Size AWG  60 C  75 C  90 C', 11),
        ('14        15    20    25', 11),
        ('12        20    25    30', 11),
        ('10        30    35    40', 11),
        ('', 8),
        ('Section 310.15 Ampacities for Conductors', 15),
        ('The ampacity of a conductor shall not be less than the load.', 11),
    ]),
    ('70-53', [
        ('Clause 5.2.1 Protection against electric shock', 15),
        ('5.2.1.1 Basic protection shall be provided by insulation of live', 11),
        ('parts or by barriers and enclosures.', 11),
        ('', 8),
        ('5.2.2.1 Automatic disconnection shall occur within the time', 11),
        ('stated in Table 41.1 of this sample.', 11),
    ]),
]

# a page with no text layer at all, the way a scan arrives
BLANK_PAGE = 'SAMPLE-4'


def build(path):
    document = pymupdf.open()
    for label, lines in PAGES:
        page = document.new_page(width=595, height=842)
        page.insert_text((40, 40), BANNER, fontsize=9, color=(0.7, 0, 0))
        y = 80
        for text, size in lines:
            if text:
                page.insert_text((40, y), text, fontsize=size)
            y += size + 8
        page.insert_text((520, 800), label, fontsize=9)
    # a page with no text layer at all, the way a scan arrives
    blank = document.new_page(width=595, height=842)
    blank.draw_rect(pymupdf.Rect(40, 40, 555, 800), color=(0.8, 0.8, 0.8))
    document.save(path)
    document.close()
    return path


if __name__ == '__main__':
    target = sys.argv[1] if len(sys.argv) > 1 else 'sample-code.pdf'
    print(build(target))
