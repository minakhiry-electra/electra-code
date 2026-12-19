# -*- coding: utf-8 -*-
"""Visual evidence: the page image, and a table built from the code's own text.

Two different things live here.

* The page image is the original document page, with the relevant lines
  outlined. It is drawn by :mod:`electra.render` from the PDF itself, so it is
  evidence, not an illustration.

* The table is generated from what was extracted. Every cell is a value that
  already exists in the database — the clause number, the exact words of the
  requirement, the printed page. Nothing is paraphrased and nothing is
  invented to fill a cell, which is why the table can be trusted the same way
  the citation can.

Pillow is used when it is installed, because a PNG is what people paste into a
report. Without Pillow the same table is drawn as SVG, which every browser
renders, so the feature never depends on an extra install.
"""

import io
import os
import re
import textwrap

try:
    from PIL import Image, ImageDraw, ImageFont
    HAVE_PILLOW = True
except ImportError:                                    # pragma: no cover
    HAVE_PILLOW = False

NAVY = (10, 17, 32)
NAVY_SOFT = (17, 26, 45)
WHITE = (245, 248, 252)
GREY = (150, 163, 184)
BLUE = (45, 127, 249)
TEAL = (20, 184, 166)
ORANGE = (245, 158, 11)
RED = (239, 68, 68)

LEVEL_COLOURS = {
    'mandatory': RED,
    'recommendation': ORANGE,
    'note': GREY,
    'definition': TEAL,
    'statement': BLUE,
}

FONT_CANDIDATES = [
    ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', True),
    ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', True),
    ('/Library/Fonts/Arial.ttf', True),
    ('/System/Library/Fonts/Supplemental/Arial.ttf', True),
    ('/System/Library/Fonts/Helvetica.ttc', True),
    ('C:/Windows/Fonts/segoeui.ttf', True),
    ('C:/Windows/Fonts/arial.ttf', True),
    ('C:/Windows/Fonts/calibri.ttf', True),
]

BOLD_CANDIDATES = [
    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
    '/Library/Fonts/Arial Bold.ttf',
    '/System/Library/Fonts/Supplemental/Arial Bold.ttf',
    'C:/Windows/Fonts/segoeuib.ttf',
    'C:/Windows/Fonts/arialbd.ttf',
    'C:/Windows/Fonts/calibrib.ttf',
]


def _font(size, bold=False):
    for path in (BOLD_CANDIDATES if bold else [name for name, _ok in FONT_CANDIDATES]):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _plain(text):
    """Strip the FTS highlight markers and squeeze whitespace."""
    body = re.sub(r'\[\[|\]\]', '', text or '')
    return re.sub(r'\s+', ' ', body).strip()


# ------------------------------------------------------------------ tables

def _wrap(draw, text, font, width):
    words = (text or '').split()
    if not words:
        return ['']
    lines = []
    current = ''
    for word in words:
        trial = (current + ' ' + word).strip()
        if not current or draw.textlength(trial, font=font) <= width:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def table_png(headers, rows, title, subtitle='', footer='', widths=None,
              width=1400):
    """One table as PNG bytes. Falls back to SVG when Pillow is absent."""
    if not HAVE_PILLOW:                                # pragma: no cover
        return table_svg(headers, rows, title, subtitle, footer, widths, width)

    pad = 26
    inner = width - pad * 2
    if not widths:
        widths = [inner // len(headers)] * len(headers)
    scale = float(inner) / float(sum(widths))
    widths = [int(value * scale) for value in widths]

    title_font = _font(30, bold=True)
    sub_font = _font(17)
    head_font = _font(16, bold=True)
    cell_font = _font(16)
    small_font = _font(14)

    # measure first, so the canvas is exactly as tall as the content
    probe = ImageDraw.Draw(Image.new('RGB', (10, 10)))
    line_height = 22
    head_height = 96
    column_height = 42
    row_heights = []
    wrapped = []
    for row in rows:
        cells = []
        tallest = 1
        for index, value in enumerate(row):
            lines = _wrap(probe, _plain(value), cell_font,
                          widths[index] - 20)
            cells.append(lines)
            tallest = max(tallest, len(lines))
        wrapped.append(cells)
        row_heights.append(tallest * line_height + 18)

    footer_height = 54 if footer else 20
    height = head_height + column_height + sum(row_heights) + footer_height + pad

    image = Image.new('RGB', (width, height), NAVY)
    draw = ImageDraw.Draw(image)

    # header band
    draw.rectangle([0, 0, width, head_height], fill=NAVY_SOFT)
    draw.rectangle([0, head_height - 3, width, head_height], fill=BLUE)
    draw.text((pad, 24), title, font=title_font, fill=WHITE)
    if subtitle:
        draw.text((pad, 62), subtitle, font=sub_font, fill=GREY)

    # column headers
    y = head_height
    draw.rectangle([0, y, width, y + column_height], fill=(13, 22, 40))
    x = pad
    for index, header in enumerate(headers):
        draw.text((x + 10, y + 12), header.upper(), font=head_font, fill=TEAL)
        x += widths[index]
    y += column_height

    # rows
    for row_index, cells in enumerate(wrapped):
        shade = (14, 23, 42) if row_index % 2 == 0 else (12, 20, 37)
        draw.rectangle([0, y, width, y + row_heights[row_index]], fill=shade)
        x = pad
        for column, lines in enumerate(cells):
            colour = WHITE
            if column == 0:
                colour = LEVEL_COLOURS.get(
                    (rows[row_index][0] or '').split()[0].lower(), WHITE)
            for line_index, line in enumerate(lines):
                draw.text((x + 10, y + 9 + line_index * line_height), line,
                          font=cell_font, fill=colour)
            x += widths[column]
        draw.line([0, y, width, y], fill=(24, 36, 60), width=1)
        y += row_heights[row_index]

    if footer:
        draw.line([pad, y + 12, width - pad, y + 12], fill=(30, 44, 70), width=1)
        for index, line in enumerate(textwrap.wrap(footer, 150)[:2]):
            draw.text((pad, y + 20 + index * 18), line, font=small_font,
                      fill=GREY)

    buffer = io.BytesIO()
    image.save(buffer, format='PNG', optimize=True)
    return buffer.getvalue()


def _svg_escape(text):
    return (text or '').replace('&', '&amp;').replace('<', '&lt;') \
        .replace('>', '&gt;')


def table_svg(headers, rows, title, subtitle='', footer='', widths=None,
              width=1400):
    """The same table without Pillow: plain SVG the browser draws."""
    pad = 26
    inner = width - pad * 2
    if not widths:
        widths = [inner // len(headers)] * len(headers)
    scale = float(inner) / float(sum(widths))
    widths = [int(value * scale) for value in widths]
    line_height = 22
    row_heights = []
    wrapped = []
    for row in rows:
        cells = []
        tallest = 1
        for index, value in enumerate(row):
            characters = max(12, int((widths[index] - 20) / 8.2))
            lines = textwrap.wrap(_plain(value), characters) or ['']
            cells.append(lines)
            tallest = max(tallest, len(lines))
        wrapped.append(cells)
        row_heights.append(tallest * line_height + 18)
    head_height = 96
    column_height = 42
    height = head_height + column_height + sum(row_heights) + 80

    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
             'viewBox="0 0 %d %d" font-family="DejaVu Sans, Segoe UI, Arial, '
             'sans-serif">' % (width, height, width, height),
             '<rect width="%d" height="%d" fill="#0A1120"/>' % (width, height),
             '<rect width="%d" height="%d" fill="#111A2D"/>' % (width, head_height),
             '<rect y="%d" width="%d" height="3" fill="#2D7FF9"/>'
             % (head_height - 3, width),
             '<text x="%d" y="46" fill="#F5F8FC" font-size="30" '
             'font-weight="700">%s</text>' % (pad, _svg_escape(title))]
    if subtitle:
        parts.append('<text x="%d" y="76" fill="#96A3B8" font-size="17">%s'
                     '</text>' % (pad, _svg_escape(subtitle)))
    y = head_height
    parts.append('<rect y="%d" width="%d" height="%d" fill="#0D1628"/>'
                 % (y, width, column_height))
    x = pad
    for index, header in enumerate(headers):
        parts.append('<text x="%d" y="%d" fill="#14B8A6" font-size="15" '
                     'font-weight="700">%s</text>'
                     % (x + 10, y + 27, _svg_escape(header.upper())))
        x += widths[index]
    y += column_height
    for row_index, cells in enumerate(wrapped):
        shade = '#0E172A' if row_index % 2 == 0 else '#0C1425'
        parts.append('<rect y="%d" width="%d" height="%d" fill="%s"/>'
                     % (y, width, row_heights[row_index], shade))
        x = pad
        for column, lines in enumerate(cells):
            colour = '#F5F8FC'
            if column == 0:
                key = (rows[row_index][0] or '').split()[0].lower()
                colour = {'mandatory': '#EF4444', 'recommendation': '#F59E0B',
                          'note': '#96A3B8', 'definition': '#14B8A6',
                          'statement': '#2D7FF9'}.get(key, '#F5F8FC')
            for line_index, line in enumerate(lines):
                parts.append('<text x="%d" y="%d" fill="%s" font-size="15">%s'
                             '</text>' % (x + 10, y + 24 + line_index * line_height,
                                          colour, _svg_escape(line)))
            x += widths[column]
        y += row_heights[row_index]
    if footer:
        parts.append('<text x="%d" y="%d" fill="#96A3B8" font-size="14">%s'
                     '</text>' % (pad, y + 34, _svg_escape(footer[:180])))
    parts.append('</svg>')
    return ''.join(parts).encode('utf-8')


def requirements_table(requirements, question):
    """The requirement table for one answer."""
    headers = ['Type', 'Clause', 'Requirement (exact text from the code)',
               'Page', 'Document']
    widths = [172, 100, 738, 120, 222]
    rows = []
    for item in requirements:
        rows.append([
            item.get('level_label') or '',
            item.get('number') or '',
            item.get('text') or '',
            (item.get('printed_label') or '') or
            ('PDF %s' % (int(item['pdf_index']) + 1) if item.get('pdf_index') is not None else ''),
            ' '.join([item.get('code_name') or '', item.get('edition') or '']).strip()
            or (item.get('document_title') or ''),
        ])
    footer = ('Generated from the indexed documents only. Question: %s. '
              'Every row is the code\'s own wording, with its page.'
              % question)
    return table_png(headers, rows, 'ELECTRA CODE — requirement table',
                     question, footer, widths)


def checklist_table(checklist, question):
    headers = ['#', 'Clause', 'Mandatory requirement', 'Page']
    widths = [50, 110, 1050, 142]
    rows = []
    for index, item in enumerate(checklist, 1):
        rows.append([str(index), item.get('number') or '',
                     item.get('text') or '', item.get('citation') or ''])
    footer = ('Every line above comes from a clause that uses mandatory '
              'language in the indexed documents. Question: %s.' % question)
    return table_png(headers, rows, 'ELECTRA CODE — design checklist',
                     question, footer, widths)


def crop_to_boxes(png_bytes, boxes, margin=18):
    """Trim a page image down to the highlighted region, if Pillow is here."""
    if not HAVE_PILLOW or not boxes:
        return png_bytes
    try:
        image = Image.open(io.BytesIO(png_bytes))
        xs = []
        ys = []
        for box in boxes:
            xs += [box[0], box[2]]
            ys += [box[1], box[3]]
        left = max(0, min(xs) - margin)
        top = max(0, min(ys) - margin)
        right = min(image.width, max(xs) + margin)
        bottom = min(image.height, max(ys) + margin)
        if right - left < 40 or bottom - top < 40:
            return png_bytes
        buffer = io.BytesIO()
        image.crop((int(left), int(top), int(right), int(bottom))).save(
            buffer, format='PNG', optimize=True)
        return buffer.getvalue()
    except Exception:
        return png_bytes


def compare_table(result):
    """One row per document, with the numbers the document itself states."""
    headers = ['Document', 'Clause', 'What it says', 'Numbers in it', 'Page']
    widths = [190, 120, 640, 230, 142]
    rows = []
    for column in result.get('columns') or []:
        document = column.get('document') or {}
        label = ' '.join([document.get('code_name') or document.get('title') or '',
                          document.get('edition') or '']).strip()
        items = column.get('requirements') or []
        if not items:
            rows.append([label, '—',
                         'No verified requirement found for this question in '
                         'this document.', '—', '—'])
            continue
        for index, item in enumerate(items):
            numbers = ', '.join(entry['raw'] for entry in
                                _numbers_for(column, item))
            rows.append([
                label if index == 0 else '',
                item.get('number') or '',
                _plain(item.get('snippet') or ''),
                numbers or '—',
                item.get('printed_label') or
                ('PDF %d' % (int(item['pdf_index']) + 1)
                 if item.get('pdf_index') is not None else ''),
            ])
    footer = ('Numbers are read straight out of each document and are not '
              'converted. Question: %s.' % (result.get('question') or ''))
    return table_png(headers, rows, 'ELECTRA CODE — code comparison',
                     result.get('question') or '', footer, widths)


def _numbers_for(column, item):
    """The values that sit inside one requirement's own snippet."""
    import re as _re
    from electra import assistant as _assistant
    text = item.get('snippet') or ''
    return _assistant.extract_values(text)
