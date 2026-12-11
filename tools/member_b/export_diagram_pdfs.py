"""Export the selected native diagram PNGs as standalone, bookmarked PDFs.

One source pixel occupies one PDF point, so the full diagrams can be inspected
without reducing labels to fit a small paper sheet. Native EMFs and LDM/PDM
sources remain the editable/vector alternatives. This command writes only B's
two diagram PDFs and their source/output hash record; it does not open a DB.
"""
import hashlib
from io import BytesIO
import json
from pathlib import Path

from PIL import Image
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / 'docs/member-b'
EXPORTS = {
    '01_LDM.pdf': ('Logical data model', 'ldm', [
        ('All entities and identifiers', 'Overview of the 11 entities and the selected logical relationships.'),
        ('Commerce detail', 'Addresses, orders, order lines, products, complaints and optional payments.'),
        ('Users and catalog', 'Users, categories, products, carts, favorites, addresses and notices.'),
        ('Required relationship types', '1:1, 1:N, N:1 and N:N, including minimum and maximum participation.'),
    ]),
    '02_PDM.pdf': ('Physical data model', 'pdm', [
        ('All tables and keys', 'Current contract: 11 tables, 64 columns and 14 foreign keys.'),
        ('Commerce detail', 'Types, keys and foreign-key paths for the commerce tables.'),
        ('Users and catalog', 'Types, keys and relationships for users, products and catalog tables.'),
    ]),
}


def digest(path, *, normalize=False):
    data = path.read_bytes()
    return hashlib.sha256(data.replace(b'\r\n', b'\n') if normalize else data).hexdigest()


def font_pair():
    # The existing English contribution uses Times New Roman. Permit the same
    # installed font on another authoring OS; PDF core Times is a fallback.
    fonts = Path('C:/Windows/Fonts')
    if (fonts / 'times.ttf').exists() and (fonts / 'timesbd.ttf').exists():
        pdfmetrics.registerFont(TTFont('MemberBTimes', str(fonts / 'times.ttf')))
        pdfmetrics.registerFont(TTFont('MemberBTimesBold', str(fonts / 'timesbd.ttf')))
        return 'MemberBTimes', 'MemberBTimesBold'
    return 'Times-Roman', 'Times-Bold'


def build():
    regular, bold = font_pair()
    # Check every input before writing either final document.
    for _, kind, views in EXPORTS.values():
        for number, _ in enumerate(views, 1):
            path = DOCS / f'diagrams/3nf-{kind}-{number:02}.png'
            with Image.open(path) as picture:
                picture.verify()
    outputs = {}
    record = {'source': 'sql/online_shopping.sql',
              'source_sha256_lf': digest(ROOT / 'sql/online_shopping.sql', normalize=True),
              'representation': 'One native PNG export per page; native EMF and LDM/PDM are supplied separately.',
              'label_scale': 'One source pixel per PDF point; no diagram downscaling.',
              'exports': []}
    for filename, (title, kind, views) in EXPORTS.items():
        buffer = BytesIO()
        pdf = canvas.Canvas(buffer, pageCompression=1, invariant=1)
        pdf.setTitle(f'Online Shopping - Selected 3NF {title}')
        pdf.setAuthor('Member B')
        pdf.setSubject('Selected 3NF design, matching the integrated team SQL')
        source = f'models/member-b/normalization/OnlineShopping_3NF.{kind}'
        pages = []
        for number, (heading, caption) in enumerate(views, 1):
            image_path = DOCS / f'diagrams/3nf-{kind}-{number:02}.png'
            with Image.open(image_path) as picture:
                width, height = picture.size
            margin, header, footer = 24, 76, 54
            page_width, page_height = width + 2 * margin, height + header + footer
            pdf.setPageSize((page_width, page_height))
            pdf.bookmarkPage(f'{kind}-{number}')
            pdf.addOutlineEntry(f'{number}. {heading}', f'{kind}-{number}', level=0)
            pdf.setFont(bold, 18)
            pdf.drawString(margin, page_height - 28, f'{title}: {heading}')
            pdf.setFont(regular, 10.5)
            pdf.drawString(margin, page_height - 46, 'Online Shopping Platform - selected integrated 3NF design')
            pdf.drawString(margin, page_height - 62, 'Editable source: ' + source)
            pdf.drawImage(ImageReader(str(image_path)), margin, footer, width=width, height=height)
            pdf.drawString(margin, 36, caption)
            pdf.drawString(margin, 20, f'Native export: {image_path.relative_to(ROOT).as_posix()}')
            pdf.drawRightString(page_width - margin, 20, f'{number} / {len(views)}')
            pdf.showPage()
            pages.append({'page': number, 'heading': heading,
                          'source_png': image_path.relative_to(ROOT).as_posix(),
                          'source_png_sha256': digest(image_path),
                          'diagram_pixels': [width, height], 'page_points': [page_width, page_height]})
        pdf.save()
        payload = buffer.getvalue()
        outputs[DOCS / filename] = payload
        record['exports'].append({'file': (DOCS / filename).relative_to(ROOT).as_posix(),
                                  'sha256': hashlib.sha256(payload).hexdigest(),
                                  'native_source': source,
                                  'native_sha256_lf': digest(ROOT / source, normalize=True),
                                  'pages': pages})
    for path, payload in outputs.items():
        path.write_bytes(payload)
    evidence = DOCS / 'evidence/diagram-pdfs.json'
    evidence.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'PDFs': len(outputs), 'pages': sum(len(e['pages']) for e in record['exports']),
                      'source_sha256_lf': record['source_sha256_lf']}))


if __name__ == '__main__':
    build()
