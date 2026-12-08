"""Draft 10-slide English demo deck for Member D. No metrics or fake screenshots."""
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'DBMS-Online-Shopping-Demo-D.pptx'
INK = RGBColor(0x16, 0x2A, 0x43)
MUTED = RGBColor(0x60, 0x71, 0x8A)
ACCENT = RGBColor(0x24, 0x5C, 0xDA)
TBC = RGBColor(0xA8, 0x5B, 0x12)

SLIDES = [
    ('Online Shopping Platform', [
        'Database System course project — draft demo deck',
        'Presenter: Member D (group leader, Product CRUD)',
        'Team roles A / B / C / D / E only — no student numbers',
        '[TBC: official course title, semester, submission date]',
    ]),
    ('Requirements and scope', [
        'Normalized shopping schema, at least ten entities',
        'Web Product create / read / update / delete',
        'Nine SQL demonstration categories — owned by E [TBC]',
        'This talk covers product only; B/E/A materials stay [TBC]',
    ]),
    ('Team responsibilities', [
        'A — requirements and final report [TBC]',
        'B — LDM / PDM, selected 3NF figures [TBC: insert B files]',
        'C — sql/online_shopping.sql and the user module (merged)',
        'D — Product CRUD pages and this draft deck',
        'E — nine query demonstrations [TBC: insert E screenshots]',
    ]),
    ('Modelling: the product table', [
        'product(product_id, seller_id, category_id, sku, title, …)',
        'sku UNIQUE; price > 0; stock >= 0; status in {0 listed off, 1 listed}',
        'order_item makes Order–Product N:N; favorite and cart use product_id',
        '[TBC: paste B’s approved LDM/PDM here — do not redraw]',
    ]),
    ('Product module functions', [
        'web/product.php — list / add / edit / delete',
        'web/includes/product_functions.php — prepared statements only',
        'Reuses C’s auth_check, CSRF and escape_html',
        'Seller edits own rows; administrator may view every status',
    ]),
    ('Demonstration structure', [
        '1. Sign in through index.php [TBC: lab account]',
        '2. List listed products and apply title/category filters',
        '3. Add, edit, then delete an unreferenced product',
        '4. Show an English block when order_item still references the row',
        '5. Show a non-owner denied on POST [TBC: live screenshot slots]',
    ]),
    ('Integrity and security', [
        'Prepared statements for filters and mutations',
        'CSRF on POST; GET does not delete',
        'Server-side ownership checks, not only hidden buttons',
        'Duplicate SKU / CHECK failures mapped to English sentences',
        '[TBC: one E receipt screenshot if E supplies it]',
    ]),
    ('Challenges and remaining work', [
        'Rewrote the Dec 1 item/condition/Sold=2 draft onto product',
        'home.php and admin.php stay historical (C intercept remains)',
        'Checkout, stock decrement, complaints: not in this delivery [TBC]',
        'Soft-delete versus physical delete: team decision [TBC]',
    ]),
    ('Role of Member D', [
        'Owns Product CRUD against the selected 3NF product table',
        'Does not edit C’s install script or db_functions.php',
        'HTTP tests ride C’s owned-instance harness',
        'This PPT is a draft — missing pieces stay marked [TBC]',
    ]),
    ('Integration status', [
        'C’s schema is on main; this branch adds Product CRUD',
        'B’s figures for the talk: [TBC]',
        'E’s nine query screens: [TBC]',
        'A’s report wording and slide order: [TBC]',
        'Combined live demo on the submission machine: [TBC]',
    ]),
]


def style_run(run, size, bold=False, color=INK):
    run.font.name = 'Calibri'
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def add_slide(prs, title, bullets):
    layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(layout)
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor(0xF5, 0xF7, 0xFB)
    box = slide.shapes.add_textbox(Inches(0.55), Inches(0.35), Inches(12.3), Inches(1.1))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = title
    style_run(run, 32, True)
    body = slide.shapes.add_textbox(Inches(0.6), Inches(1.55), Inches(12.2), Inches(5.5))
    tf = body.text_frame
    tf.word_wrap = True
    for i, line in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(10)
        run = p.add_run()
        run.text = '•  ' + line
        style_run(run, 20, color=TBC if '[TBC' in line else INK)
    foot = slide.shapes.add_textbox(Inches(0.55), Inches(6.85), Inches(12.3), Inches(0.4))
    p = foot.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    run = p.add_run()
    run.text = 'Draft — Member D Product CRUD  ·  [TBC] items are not finished'
    style_run(run, 12, color=MUTED)


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    for title, bullets in SLIDES:
        add_slide(prs, title, bullets)
    prs.save(OUT)
    print(OUT, len(prs.slides), 'slides')


if __name__ == '__main__':
    main()
