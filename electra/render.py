# -*- coding: utf-8 -*-
"""A page of the original document as an image, with the clause marked on it.

This is the part that makes a citation checkable: the engineer sees the page
as the publisher printed it, with the paragraph the answer came from outlined
in place.
"""

import io
import json

try:
    import pymupdf
except ImportError:                                    # pragma: no cover
    try:
        import fitz as pymupdf
    except ImportError:
        pymupdf = None


def page_png(path, pdf_index, boxes=None, scale=2.0, colour=(1.0, 0.36, 0.0)):
    """PNG bytes for one page, with the given rectangles outlined."""
    if pymupdf is None:
        raise RuntimeError('PyMuPDF is not installed: pip install pymupdf')
    document = pymupdf.open(path)
    try:
        if pdf_index < 0 or pdf_index >= document.page_count:
            raise ValueError('That page is not in this document.')
        page = document[pdf_index]
        for box in boxes or []:
            try:
                rectangle = pymupdf.Rect(box[0], box[1], box[2], box[3])
                page.draw_rect(rectangle, color=colour, width=1.2)
            except Exception:
                continue
        pixmap = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale))
        return pixmap.tobytes('png')
    finally:
        document.close()


def parse_boxes(value):
    """The stored rectangle list, forgiving of anything malformed."""
    if not value:
        return []
    if isinstance(value, list):
        return value
    try:
        found = json.loads(value)
    except Exception:
        return []
    out = []
    for box in found:
        try:
            if len(box) == 4:
                out.append([float(box[0]), float(box[1]), float(box[2]),
                            float(box[3])])
        except Exception:
            continue
    return out


def thumbnail(path, pdf_index=0, scale=0.4):
    return page_png(path, pdf_index, [], scale)
