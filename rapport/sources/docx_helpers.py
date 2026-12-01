"""Moteur de mise en page du rapport (python-docx) — normes usuelles des rapports
d'ingénieurs en Tunisie : A4, Times New Roman 12, interligne 1,5, texte justifié,
pages préliminaires numérotées en chiffres romains, corps en chiffres arabes,
légendes « Figure x.y » sous les figures et « Tableau x.y » au-dessus des tableaux.
"""
import re

from PIL import Image
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT = 'Times New Roman'
MONO = 'Consolas'
BLUE = RGBColor(0x1F, 0x38, 0x64)
TEXT_WIDTH_CM = 15.5          # 21 - 3 (gauche) - 2.5 (droite)


def _set_font(style_or_run, name=FONT, size=None, bold=None, italic=None, color=None):
    f = style_or_run.font
    f.name = name
    if size:
        f.size = Pt(size)
    if bold is not None:
        f.bold = bold
    if italic is not None:
        f.italic = italic
    if color is not None:
        f.color.rgb = color
    el = style_or_run.element
    rpr = el.get_or_add_rPr()
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts')
        rpr.insert(0, rfonts)
    for att in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'):
        rfonts.set(qn(att), name)
    for att in ('w:asciiTheme', 'w:hAnsiTheme', 'w:eastAsiaTheme', 'w:cstheme'):
        if rfonts.get(qn(att)) is not None:
            del rfonts.attrib[qn(att)]


def _shade(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hex_color)
    tcPr.append(shd)


def _add_field(run, instr, placeholder='1'):
    for kind, text in (('begin', None), ('instr', instr), ('separate', None), ('text', placeholder), ('end', None)):
        if kind == 'instr':
            it = OxmlElement('w:instrText')
            it.set(qn('xml:space'), 'preserve')
            it.text = text
            run._r.append(it)
        elif kind == 'text':
            t = OxmlElement('w:t')
            t.text = text
            run._r.append(t)
        else:
            fc = OxmlElement('w:fldChar')
            fc.set(qn('w:fldCharType'), kind)
            run._r.append(fc)


def _bottom_border(paragraph, color='1F3864', size=6):
    pPr = paragraph._p.get_or_add_pPr()
    pbdr = OxmlElement('w:pBdr')
    b = OxmlElement('w:bottom')
    b.set(qn('w:val'), 'single')
    b.set(qn('w:sz'), str(size))
    b.set(qn('w:space'), '1')
    b.set(qn('w:color'), color)
    pbdr.append(b)
    pPr.append(pbdr)


def _page_numbering(section, fmt, start=None):
    sectPr = section._sectPr
    for old in sectPr.findall(qn('w:pgNumType')):
        sectPr.remove(old)
    pg = OxmlElement('w:pgNumType')
    pg.set(qn('w:fmt'), fmt)
    if start is not None:
        pg.set(qn('w:start'), str(start))
    cols = sectPr.find(qn('w:cols'))
    if cols is not None:
        cols.addprevious(pg)
    else:
        sectPr.append(pg)


class Report:
    def __init__(self, pages=None):
        self.doc = Document()
        self.pages = pages or {}          # clé -> numéro de page affiché
        self.toc = []                     # (niveau, texte)
        self.figures = []                 # texte légende
        self.tables = []
        self.chapter = 0
        self.fig_n = 0
        self.tab_n = 0
        self._setup_styles()
        s = self.doc.sections[0]
        s.page_height, s.page_width = Cm(29.7), Cm(21.0)
        s.top_margin, s.bottom_margin = Cm(2.5), Cm(2.5)
        s.left_margin, s.right_margin = Cm(3.0), Cm(2.5)
        s.header_distance, s.footer_distance = Cm(1.2), Cm(1.2)

    # ------------------------------------------------------------------ styles
    def _setup_styles(self):
        st = self.doc.styles
        normal = st['Normal']
        _set_font(normal, FONT, 12)
        pf = normal.paragraph_format
        pf.line_spacing = 1.5
        pf.space_after = Pt(6)
        pf.space_before = Pt(0)
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        specs = {'Heading 1': (18, True, BLUE, 0, 18), 'Heading 2': (14, True, BLUE, 18, 8),
                 'Heading 3': (12.5, True, RGBColor(0x2E, 0x4A, 0x7D), 12, 6)}
        for name, (size, bold, color, before, after) in specs.items():
            h = st[name]
            _set_font(h, FONT, size, bold=bold, italic=False, color=color)
            h.paragraph_format.space_before = Pt(before)
            h.paragraph_format.space_after = Pt(after)
            h.paragraph_format.line_spacing = 1.15
            h.paragraph_format.keep_with_next = True
            h.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

        for name, italic in (('Legende Figure', True), ('Legende Tableau', True)):
            cs = st.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
            cs.base_style = normal
            _set_font(cs, FONT, 11, bold=False, italic=italic)
            cs.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cs.paragraph_format.space_before = Pt(4)
            cs.paragraph_format.space_after = Pt(12)
            cs.paragraph_format.line_spacing = 1.0

        for lvl, (size, bold, indent) in {1: (12, True, 0), 2: (12, False, 0.6), 3: (11, False, 1.2)}.items():
            ts = st.add_style(f'toc {lvl}', WD_STYLE_TYPE.PARAGRAPH)
            ts.base_style = normal
            _set_font(ts, FONT, size, bold=bold)
            ts.paragraph_format.left_indent = Cm(indent)
            ts.paragraph_format.space_after = Pt(2 if lvl > 1 else 4)
            ts.paragraph_format.space_before = Pt(6 if lvl == 1 else 0)
            ts.paragraph_format.line_spacing = 1.15
            ts.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        tof = st.add_style('table of figures', WD_STYLE_TYPE.PARAGRAPH)
        tof.base_style = normal
        _set_font(tof, FONT, 11.5)
        tof.paragraph_format.line_spacing = 1.15
        tof.paragraph_format.space_after = Pt(3)
        tof.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

        lb = st['List Bullet']
        _set_font(lb, FONT, 12)
        lb.paragraph_format.line_spacing = 1.5
        lb.paragraph_format.space_after = Pt(2)
        lb.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        lb2 = st['List Bullet 2']
        _set_font(lb2, FONT, 12)
        lb2.paragraph_format.line_spacing = 1.5
        lb2.paragraph_format.space_after = Pt(2)

        pre = st.add_style('Titre preliminaire', WD_STYLE_TYPE.PARAGRAPH)
        pre.base_style = normal
        _set_font(pre, FONT, 20, bold=True, color=BLUE)
        pre.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pre.paragraph_format.space_before = Pt(12)
        pre.paragraph_format.space_after = Pt(24)

        code = st.add_style('Code', WD_STYLE_TYPE.PARAGRAPH)
        code.base_style = normal
        _set_font(code, MONO, 8.5)
        code.paragraph_format.line_spacing = 1.0
        code.paragraph_format.space_after = Pt(0)
        code.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

    # ---------------------------------------------------------------- sections
    def new_section(self, header_text=None, numbering=None, start=None, footer='link'):
        sec = self.doc.add_section(WD_SECTION.NEW_PAGE)
        # la section clonée pointe vers les mêmes parties : on délie proprement
        sec.header.is_linked_to_previous = True
        sec.header.is_linked_to_previous = False
        if numbering is None:
            for pg in sec._sectPr.findall(qn('w:pgNumType')):
                if pg.get(qn('w:start')) is not None:
                    del pg.attrib[qn('w:start')]
        hp = sec.header.paragraphs[0]
        hp.text = ''
        if header_text:
            r = hp.add_run(header_text)
            _set_font(r, FONT, 10, italic=True, color=RGBColor(0x40, 0x40, 0x40))
            hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            _bottom_border(hp, '7F7F7F', 4)
        sec.footer.is_linked_to_previous = True
        if footer == 'page':
            sec.footer.is_linked_to_previous = False
            fp = sec.footer.paragraphs[0]
            fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = fp.add_run()
            _set_font(r, FONT, 11)
            _add_field(r, ' PAGE ')
        elif footer == 'none':
            sec.footer.is_linked_to_previous = False
            sec.footer.paragraphs[0].text = ''
        if numbering:
            _page_numbering(sec, numbering, start)
        return sec

    # -------------------------------------------------------------- contenu
    def rich(self, p, text, size=None, color=None):
        """Texte avec **gras**, *italique* et `code`."""
        for part in re.split(r'(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)', text):
            if not part:
                continue
            if part.startswith('**'):
                r = p.add_run(part[2:-2])
                r.bold = True
            elif part.startswith('`'):
                r = p.add_run(part[1:-1])
                _set_font(r, MONO, (size or 12) - 1.5)
                continue
            elif part.startswith('*'):
                r = p.add_run(part[1:-1])
                r.italic = True
            else:
                r = p.add_run(part)
            if size:
                r.font.size = Pt(size)
            if color is not None:
                r.font.color.rgb = color
        return p

    def p(self, text, align=None, size=None, space_after=None, indent=True):
        par = self.doc.add_paragraph()
        self.rich(par, text, size)
        if align:
            par.alignment = align
        if indent and align is None:
            par.paragraph_format.first_line_indent = Cm(0.75)
        if space_after is not None:
            par.paragraph_format.space_after = Pt(space_after)
        return par

    def bullets(self, items, level=1):
        for it in items:
            par = self.doc.add_paragraph(style='List Bullet' if level == 1 else 'List Bullet 2')
            self.rich(par, it)

    def h1(self, title, number=True, header=None):
        """Nouveau chapitre (nouvelle section, en-tête courant)."""
        if number:
            self.chapter += 1
            self.fig_n = self.tab_n = 0
            label = f'Chapitre {self.chapter} : {title}'
        else:
            label = title
        self.new_section(header_text=header or label)
        if number:
            # page de titre de chapitre « à la tunisienne »
            par = self.doc.add_paragraph()
            par.paragraph_format.space_before = Pt(60)
        h = self.doc.add_heading(label, level=1)
        if number:
            h.alignment = WD_ALIGN_PARAGRAPH.CENTER
            _bottom_border(h, '1F3864', 12)
        self.toc.append((1, label))
        return h

    def h2(self, title):
        self.doc.add_heading(title, level=2)
        self.toc.append((2, title))

    def h3(self, title):
        self.doc.add_heading(title, level=3)
        self.toc.append((3, title))

    def figure(self, path, caption, width_cm=15.0, max_h_cm=19.5):
        with Image.open(path) as im:
            w, h = im.size
        width = min(width_cm, TEXT_WIDTH_CM)
        if width * h / w > max_h_cm:
            width = max_h_cm * w / h
        par = self.doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.keep_with_next = True
        par.paragraph_format.space_before = Pt(6)
        par.paragraph_format.line_spacing = 1.0
        par.add_run().add_picture(path, width=Cm(width))
        return self._caption_fig(caption)

    def _caption_fig(self, caption):
        self.fig_n += 1
        label = f'Figure {self.chapter}.{self.fig_n} : {caption}'
        self.doc.add_paragraph(label, style='Legende Figure')
        self.figures.append(label)
        return f'{self.chapter}.{self.fig_n}'

    def placeholder(self, caption, hint, height_cm=6.0):
        """Cadre réservé à une capture d'écran à insérer par les étudiants."""
        t = self.doc.add_table(rows=1, cols=1)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.style = 'Table Grid'
        self._fix_widths(t, [14.0])
        cell = t.rows[0].cells[0]
        _shade(cell, 'F2F2F2')
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        tr = t.rows[0]._tr
        trPr = tr.get_or_add_trPr()
        hgt = OxmlElement('w:trHeight')
        hgt.set(qn('w:val'), str(int(height_cm * 567)))
        hgt.set(qn('w:hRule'), 'exact')
        trPr.append(hgt)
        par = cell.paragraphs[0]
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = par.add_run('[ Capture d\'écran à insérer ]')
        _set_font(r, FONT, 12, bold=True, color=RGBColor(0x80, 0x80, 0x80))
        par2 = cell.add_paragraph()
        par2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r2 = par2.add_run(hint)
        _set_font(r2, FONT, 10, italic=True, color=RGBColor(0x80, 0x80, 0x80))
        par2.paragraph_format.line_spacing = 1.1
        cell.paragraphs[0].paragraph_format.keep_with_next = True
        par2.paragraph_format.keep_with_next = True
        return self._caption_fig(caption)

    def table(self, caption, headers, rows, widths=None, size=10.5, header_fill='1F3864', first_col_bold=False,
              align_center_cols=()):
        self.tab_n += 1
        label = f'Tableau {self.chapter}.{self.tab_n} : {caption}'
        cap = self.doc.add_paragraph(label, style='Legende Tableau')
        cap.paragraph_format.keep_with_next = True
        cap.paragraph_format.space_after = Pt(4)
        self.tables.append(label)
        t = self.doc.add_table(rows=1, cols=len(headers))
        t.style = 'Table Grid'
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, htxt in enumerate(headers):
            c = t.rows[0].cells[i]
            c.text = ''
            par = c.paragraphs[0]
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = par.add_run(htxt)
            _set_font(r, FONT, size, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF) if header_fill == '1F3864' else None)
            par.paragraph_format.line_spacing = 1.0
            par.paragraph_format.space_after = Pt(2)
            _shade(c, header_fill)
        # répéter l'en-tête sur chaque page
        trPr = t.rows[0]._tr.get_or_add_trPr()
        th = OxmlElement('w:tblHeader')
        th.set(qn('w:val'), 'true')
        trPr.append(th)
        for ri, row in enumerate(rows):
            cells = t.add_row().cells
            for i, val in enumerate(row):
                c = cells[i]
                lines = val if isinstance(val, list) else str(val).split('\n')
                c.text = ''
                for li, line in enumerate(lines):
                    par = c.paragraphs[0] if li == 0 else c.add_paragraph()
                    par.paragraph_format.line_spacing = 1.0
                    par.paragraph_format.space_after = Pt(2)
                    par.paragraph_format.first_line_indent = Cm(0)
                    par.alignment = WD_ALIGN_PARAGRAPH.CENTER if i in align_center_cols else WD_ALIGN_PARAGRAPH.LEFT
                    self.rich(par, line, size)
                    if first_col_bold and i == 0:
                        for r in par.runs:
                            r.bold = True
                if ri % 2 == 1:
                    _shade(c, 'EEF3FA')
        if not widths:
            widths = [TEXT_WIDTH_CM / len(headers)] * len(headers)
        self._fix_widths(t, widths)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)
        return t

    @staticmethod
    def _fix_widths(t, widths):
        t.autofit = False
        tblPr = t._tbl.tblPr
        tblW = tblPr.find(qn('w:tblW'))
        if tblW is None:
            tblW = OxmlElement('w:tblW')
            tblPr.append(tblW)
        tblW.set(qn('w:type'), 'dxa')
        tblW.set(qn('w:w'), str(int(sum(widths) * 567)))
        for i, w in enumerate(widths):
            t.columns[i].width = Cm(w)
            for row in t.rows:
                row.cells[i].width = Cm(w)

    def code(self, text, title=None):
        if title:
            cp = self.doc.add_paragraph()
            r = cp.add_run(title)
            _set_font(r, FONT, 11, italic=True, bold=True)
            cp.paragraph_format.keep_with_next = True
            cp.paragraph_format.space_after = Pt(2)
        t = self.doc.add_table(rows=1, cols=1)
        t.style = 'Table Grid'
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        self._fix_widths(t, [TEXT_WIDTH_CM])
        cell = t.rows[0].cells[0]
        _shade(cell, 'F5F5F5')
        lines = text.strip('\n').split('\n')
        for i, line in enumerate(lines):
            par = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
            par.style = self.doc.styles['Code']
            r = par.add_run(line if line else ' ')
            _set_font(r, MONO, 8.5)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    # --------------------------------------------------------- tables auto
    def _field_block(self, instr, entries):
        """Champ Word (TOC) dont le résultat est pré-calculé : (style, texte, page)."""
        if not entries:
            entries = [('toc 1', '(vide)', '')]
        first = True
        last_par = None
        for style, text, page in entries:
            par = self.doc.add_paragraph(style=style)
            par.paragraph_format.tab_stops.add_tab_stop(Cm(TEXT_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT,
                                                        WD_TAB_LEADER.DOTS)
            if first:
                r = par.add_run()
                fc = OxmlElement('w:fldChar')
                fc.set(qn('w:fldCharType'), 'begin')
                r._r.append(fc)
                r2 = par.add_run()
                it = OxmlElement('w:instrText')
                it.set(qn('xml:space'), 'preserve')
                it.text = instr
                r2._r.append(it)
                r3 = par.add_run()
                fc2 = OxmlElement('w:fldChar')
                fc2.set(qn('w:fldCharType'), 'separate')
                r3._r.append(fc2)
                first = False
            par.add_run(text)
            par.add_run('\t' + str(page))
            last_par = par
        r = last_par.add_run()
        fc = OxmlElement('w:fldChar')
        fc.set(qn('w:fldCharType'), 'end')
        r._r.append(fc)

    def toc_field(self, toc_entries):
        entries = [(f'toc {lvl}', txt, self.pages.get(('h', txt), '')) for lvl, txt in toc_entries]
        self._field_block(' TOC \\o "1-3" \\h \\z \\u ', entries)

    def list_field(self, kind, labels):
        style = 'Legende Figure' if kind == 'fig' else 'Legende Tableau'
        entries = [('table of figures', lab, self.pages.get((kind, lab), '')) for lab in labels]
        self._field_block(f' TOC \\h \\z \\t "{style},1" ', entries)

    def save(self, path):
        self.doc.save(path)
