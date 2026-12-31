"""FPDF renderer for the compact three-page downtime record."""
from __future__ import annotations

from pathlib import Path

from fpdf import FPDF

from .record import PAGE_WIDTH

_REPLACEMENTS = {
    "\u2013": "-", "\u2014": "-", "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
    "\u2026": "...", "\u2265": ">=", "\u2264": "<=", "\u00a0": " ", "\u2022": "-", "\u2010": "-",
}


def _text(value) -> str:
    return value["text"] if isinstance(value, dict) else ("" if value is None else str(value))


class RecordPDF(FPDF):
    COLORS = {"done": (32, 104, 68), "scheduled": (36, 92, 143), "alert": (150, 57, 26),
              "info": (75, 75, 75), "unknown": (95, 95, 95)}

    def __init__(self, record: dict, config: dict):
        super().__init__(unit="mm", format="A4")
        self.record = record
        self.cfg = config
        self.set_margins(12, 12, 12)
        self.set_auto_page_break(True, margin=15)
        self.font_family_name = "Helvetica"
        font_path = config["output"].get("font_path")
        if font_path:  # optional TrueType font for full Unicode support
            self.add_font("RecordFont", "", font_path)
            self.add_font("RecordFont", "B", font_path)
            self.font_family_name = "RecordFont"
        self.layout: list[dict] = []

    # Core fonts only cover Latin-1. Without a TrueType font, other characters are replaced.
    def clean(self, s: str) -> str:
        if self.font_family_name != "Helvetica":
            return s
        for a, b in _REPLACEMENTS.items():
            s = s.replace(a, b)
        return s.encode("latin-1", "replace").decode("latin-1")

    def f(self, style: str = "", size: float = 8):
        self.set_font(self.font_family_name, style, size)

    def header(self):
        h = self.record["header"]
        out = self.cfg["output"]
        self.f("B", 10)
        self.cell(0, 5, self.clean(f"{out['record_label']}  |  {h['name']}  |  {h['patient_id']}"),
                  new_x="LMARGIN", new_y="NEXT")
        self.f("", 7.5)
        sub = f"Snapshot {h['snapshot']}"
        if self.cfg["display"].get("watermark"):
            sub += f"  |  {self.cfg['display']['watermark']}"
        self.cell(0, 4, self.clean(sub), new_x="LMARGIN", new_y="NEXT")
        self.ln(3)

    def footer(self):
        self.set_y(-11)
        self.f("", 7)
        self.set_text_color(70)
        h = self.record["header"]
        self.cell(0, 4, self.clean(f"{self.cfg['output']['footer_label']}  |  {h['patient_id']}  |  "
                                   f"Page {self.page_no()}/{{nb}}"), align="C")
        self.set_text_color(0)

    def section_title(self, title: str, sub: bool = False):
        if self.get_y() > 256:
            self.add_page()
        self.set_x(self.l_margin)
        self.f("B", 8.5 if sub else 10)
        self.set_fill_color(240 if sub else 222)
        self.cell(0, 5.5 if sub else 6.5, self.clean("  " + title), fill=True, new_x="LMARGIN", new_y="NEXT")
        self.ln(1)
        self.layout.append({"title": title, "page": self.page_no()})

    def note(self, text: str):
        self.f("", 8)
        self.multi_cell(0, 3.6, self.clean(text), align="L", new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def icon(self, kind: str, x: float, y: float):
        color = self.COLORS.get(kind, self.COLORS["info"])
        self.set_draw_color(*color)
        self.set_text_color(*color)
        self.set_line_width(0.35)
        if kind == "done":
            self.line(x, y + 1.5, x + 0.9, y + 2.5)
            self.line(x + 0.9, y + 2.5, x + 2.9, y)
        elif kind == "alert":
            self.polygon([(x, y + 3), (x + 1.6, y), (x + 3.2, y + 3)])
            self.f("B", 6)
            self.text(x + 1.2, y + 2.55, "!")
        else:
            self.ellipse(x, y, 3, 3)
            if kind in {"unknown", "info"}:
                self.f("B", 6)
                self.text(x + 1.05, y + 2.3, "?" if kind == "unknown" else "i")
        self.set_text_color(0)
        self.set_draw_color(190)
        self.set_line_width(0.15)

    def table(self, columns: list[str], rows: list[list], widths: list[float]):
        assert abs(sum(widths) - PAGE_WIDTH) < 0.01, (columns, sum(widths))
        line_h = 3.45

        def draw(values, header=False):
            self.f("B" if header else "", 7.7 if header else 8)
            heights = []
            for w, val in zip(widths, values):
                indent = 4.5 if isinstance(val, dict) else 0
                lines = self.multi_cell(w - 3 - indent, line_h, self.clean(_text(val)), dry_run=True, output="LINES")
                heights.append(len(lines) * line_h + 2.2)
            height = max(6, max(heights))
            if self.will_page_break(height):
                self.add_page()
                if not header:
                    draw(columns, True)
            x, y = self.l_margin, self.get_y()
            for w, val in zip(widths, values):
                self.set_draw_color(190)
                self.set_fill_color(239 if header else 255)
                self.rect(x, y, w, height, style="DF")
                indent = 4.5 if isinstance(val, dict) else 0
                if indent:
                    self.icon(val["kind"], x + 1.3, y + 1.5)
                self.f("B" if header else "", 7.7 if header else 8)
                self.set_xy(x + 1.5 + indent, y + 1.1)
                self.multi_cell(w - 3 - indent, line_h, self.clean(_text(val)), align="L", new_x="LEFT", new_y="NEXT")
                x += w
            self.set_xy(self.l_margin, y + height)

        draw(columns, True)
        for values in rows:
            draw(values)
        self.ln(2)

    PHOTO_W, PHOTO_H = 31.0, 38.0

    def photo_box(self, y: float):
        """Patient photo, or a neutral placeholder silhouette, at the right of section 1."""
        mode = self.cfg["output"].get("photo", "placeholder")
        x = self.l_margin + PAGE_WIDTH - self.PHOTO_W
        self.set_draw_color(150)
        self.set_line_width(0.25)
        self.rect(x, y, self.PHOTO_W, self.PHOTO_H)
        picture = self.record.get("photo")
        caption = self.cfg["output"].get("photo_caption", "Photo placeholder")
        if mode == "aria" and picture:
            import io
            self.image(io.BytesIO(picture), x=x + 0.5, y=y + 0.5, w=self.PHOTO_W - 1, h=self.PHOTO_H - 1,
                       keep_aspect_ratio=True)
            caption = "Patient photo"
        else:
            if mode == "aria":
                caption = "No photo recorded"
            cx = x + self.PHOTO_W / 2
            self.set_fill_color(214)
            self.set_draw_color(214)
            self.ellipse(cx - 6.5, y + 6, 13, 14.5, style="F")                     # head
            self.ellipse(cx - 12.5, y + 22.5, 25, 22, style="F")                    # shoulders
            self.set_fill_color(255)
            self.rect(x + 0.3, y + self.PHOTO_H, self.PHOTO_W - 0.6, 8, style="F")  # trim below frame
            self.set_draw_color(150)
            self.rect(x, y, self.PHOTO_W, self.PHOTO_H)
        self.f("", 6.8)
        self.set_text_color(70)
        self.set_xy(x - 2, y + self.PHOTO_H + 1)
        self.cell(self.PHOTO_W + 4, 3.5, self.clean(caption), align="C")
        self.set_text_color(0)
        self.set_draw_color(190)
        self.set_line_width(0.15)

    def demographics(self, rows: list[list[str]]):
        show_photo = self.cfg["output"].get("photo", "placeholder") != "none"
        label_w = 36
        value_w = PAGE_WIDTH - label_w - (self.PHOTO_W + 4 if show_photo else 0)
        y0 = self.get_y()
        if show_photo:
            self.photo_box(y0)
            self.set_xy(self.l_margin, y0)
        for label, value in rows:
            self.f("B", 8)
            self.cell(label_w, 4.9, self.clean(label))
            self.f("", 8)
            self.multi_cell(value_w, 4.9, self.clean(value), new_x="LMARGIN", new_y="NEXT")
        if show_photo:
            self.set_y(max(self.get_y(), y0 + self.PHOTO_H + 5))
        self.layout.append({"title": "photo:" + self.cfg["output"].get("photo", "placeholder"), "page": self.page_no()})
        self.ln(2)

    def block(self, b: dict):
        self.section_title(b["title"], b.get("sub", False))
        if "demographics" in b:
            self.demographics(b["demographics"])
        if b.get("columns"):
            self.table(b["columns"], b["rows"], b["widths"])
        if b.get("note"):
            self.note(b["note"])


def render_pdf(record: dict, config: dict, path: str | Path, title: str = "Downtime clinical record") -> dict:
    pdf = RecordPDF(record, config)
    pdf.alias_nb_pages()
    pdf.set_title(title)
    pdf.set_author("")
    pdf.set_creator("rt-downtime-clinical-record (FPDF)")
    for page in record["pages"]:
        pdf.add_page()
        for b in page:
            pdf.block(b)
    if record.get("appendix"):
        pdf.add_page()
        for b in record["appendix"]:
            pdf.block(b)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(path))
    return {"pages": pdf.page_no(), "sections": pdf.layout, "path": str(path)}
