"""Crash-proof server-side file & styled PDF builder for RAMI."""
import base64
import mimetypes
import re
from typing import Any

from fpdf import FPDF

_FILE_BLOCK_RE = re.compile(
    r"\[FILE:\s*([^\]]+?)\s*\](.*?)(?:\[/FILE\]|$)",
    re.DOTALL | re.IGNORECASE,
)

_EXPLICIT_PDF_RE = re.compile(r"\bpdf\b", re.IGNORECASE)
_EXPLICIT_HTML_RE = re.compile(r"\b(html|webpage|web page)\b", re.IGNORECASE)
_BUILD_VERB_RE = re.compile(
    r"\b(create|make|generate|export|download|send|build|write|give|turn|convert|save)\b",
    re.IGNORECASE,
)

_UNICODE_REPLACEMENTS = {
    "\u2014": "--",
    "\u2013": "-",
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2022": "-",
    "\u2026": "...",
    "\u00a0": " ",
}


def _safe_latin1(text: str) -> str:
    for src, dst in _UNICODE_REPLACEMENTS.items():
        text = text.replace(src, dst)
    # Break any long unbroken token (>70 chars, such as URLs) so FPDF never overflows
    text = re.sub(r"(\S{70})", r"\1 ", text)
    return text.encode("latin-1", errors="ignore").decode("latin-1")


def _strip_code_fences(text: str) -> str:
    cleaned = re.sub(r"^```[a-zA-Z0-9_-]*\s*\n", "", text.strip())
    cleaned = re.sub(r"\n```\s*$", "", cleaned)
    return cleaned.strip()


def _derive_filename(body: str, ext: str) -> str:
    for line in body.splitlines():
        if line.startswith("# "):
            raw = re.sub(r"[^A-Za-z0-9_-]+", "_", line[2:].strip()).strip("_")
            if raw:
                return f"{raw[:45]}.{ext}"
    return f"RAMI_Document.{ext}"


class _StyledPDF(FPDF):
    def __init__(self, theme: str = "dark", doc_title: str = "RAMI Document") -> None:
        super().__init__()
        self.theme = theme
        self.doc_title = _safe_latin1(doc_title)
        self.set_margins(10, 12, 10)
        self.set_auto_page_break(auto=True, margin=16)

    def header(self) -> None:
        if self.theme == "dark":
            self.set_fill_color(11, 18, 32)
            self.rect(0, 0, 210, 297, "F")
            self.set_text_color(56, 189, 248)
        else:
            self.set_text_color(30, 58, 138)
        self.set_x(10)
        self.set_font("Helvetica", "B", 8)
        self.cell(190, 6, f"RAMI AI  |  {self.doc_title[:65]}", align="R")
        self.ln(8)
        self.set_x(10)

    def footer(self) -> None:
        self.set_y(-12)
        self.set_x(10)
        if self.theme == "dark":
            self.set_text_color(148, 163, 184)
        else:
            self.set_text_color(100, 116, 139)
        self.set_font("Helvetica", "", 8)
        self.cell(190, 8, f"Page {self.page_no()}", align="C")


def _write_block(pdf: _StyledPDF, line_h: float, text: str, fill: bool = False) -> None:
    """Safely render a wrapped line at full printable width (190mm)."""
    safe_txt = _safe_latin1(text)
    if not safe_txt:
        return
    pdf.set_x(10)
    try:
        pdf.multi_cell(190, line_h, safe_txt, fill=fill)
    except Exception:
        # Fallback: hard-wrap at 85 chars if a line still triggers FPDF width limits
        chunks = [safe_txt[i : i + 85] for i in range(0, len(safe_txt), 85)]
        for chunk in chunks:
            pdf.set_x(10)
            pdf.cell(190, line_h, chunk, fill=fill)
            pdf.ln(line_h)


def _render_styled_pdf(
    raw_markdown: str, fallback_title: str, default_theme: str = "dark"
) -> bytes:
    theme = default_theme
    body = _strip_code_fences(raw_markdown)

    style_match = re.match(
        r"^\[STYLE:\s*(dark|executive)\s*\]\s*", body, re.IGNORECASE
    )
    if style_match:
        theme = style_match.group(1).lower()
        body = body[style_match.end() :].strip()

    title = fallback_title
    for line in body.splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
            break

    pdf = _StyledPDF(theme=theme, doc_title=title)
    pdf.add_page()

    if theme == "dark":
        h1_rgb = (56, 189, 248)
        h2_rgb = (125, 211, 252)
        text_rgb = (226, 232, 240)
        card_fill = (19, 31, 54)
        border_rgb = (56, 189, 248)
    else:
        h1_rgb = (15, 23, 42)
        h2_rgb = (37, 99, 235)
        text_rgb = (30, 41, 59)
        card_fill = (241, 245, 249)
        border_rgb = (37, 99, 235)

    for raw_line in body.splitlines():
        stripped = raw_line.strip()

        if not stripped:
            pdf.ln(3)
            continue

        if stripped.startswith("# "):
            pdf.set_font("Helvetica", "B", 17)
            pdf.set_text_color(*h1_rgb)
            _write_block(pdf, 9, stripped[2:].strip())
            pdf.set_draw_color(*border_rgb)
            pdf.line(10, pdf.get_y() + 1, 200, pdf.get_y() + 1)
            pdf.ln(5)
        elif stripped.startswith("## "):
            pdf.ln(2)
            pdf.set_font("Helvetica", "B", 13)
            pdf.set_text_color(*h2_rgb)
            _write_block(pdf, 7, stripped[3:].strip())
            pdf.ln(1)
        elif stripped.startswith("### "):
            pdf.set_font("Helvetica", "B", 11)
            pdf.set_text_color(*h2_rgb)
            _write_block(pdf, 6, stripped[4:].strip())
        elif stripped.startswith("> "):
            pdf.set_fill_color(*card_fill)
            pdf.set_text_color(*text_rgb)
            pdf.set_font("Helvetica", "I", 10)
            _write_block(pdf, 6, f"  {stripped[2:].strip()}", fill=True)
            pdf.ln(2)
        elif stripped.startswith(("- ", "* ")):
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(*text_rgb)
            _write_block(pdf, 6, f"  -  {stripped[2:].strip()}")
        elif stripped.startswith("|") and stripped.endswith("|"):
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if all(set(c) <= {"-", ":"} for c in cells if c):
                continue
            pdf.set_x(10)
            pdf.set_fill_color(*card_fill)
            pdf.set_text_color(*text_rgb)
            pdf.set_font("Helvetica", "B", 8)
            col_w = 190.0 / max(1, len(cells))
            max_chars = max(6, int(col_w / 2.2))
            for cell in cells:
                pdf.cell(col_w, 7, _safe_latin1(cell)[:max_chars], border=1, fill=True)
            pdf.ln()
            pdf.set_x(10)
        else:
            clean_p = re.sub(r"\*\*(.+?)\*\*", r"\1", stripped)
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(*text_rgb)
            _write_block(pdf, 6, clean_p)

    raw_out = pdf.output()
    if isinstance(raw_out, str):
        return raw_out.encode("latin-1", errors="ignore")
    return bytes(raw_out)


def extract_and_build_file(
    reply_text: str, user_prompt: str = ""
) -> tuple[str, dict[str, Any] | None]:
    """Extract [FILE:filename.ext]...[/FILE] or auto-build requested PDF/HTML."""
    if not reply_text:
        return "", None

    match = _FILE_BLOCK_RE.search(reply_text)
    if match:
        raw_name = match.group(1).strip().split("/")[-1].split("\\")[-1]
        filename = re.sub(r"[^A-Za-z0-9._-]", "_", raw_name) or "rami_output.txt"
        content = _strip_code_fences(match.group(2))
        cleaned_reply = (
            reply_text[: match.start()].rstrip()
            + "\n\n"
            + reply_text[match.end() :].lstrip()
        ).strip()
    elif (
        user_prompt
        and len(reply_text.strip()) >= 100
        and _BUILD_VERB_RE.search(user_prompt)
        and (_EXPLICIT_PDF_RE.search(user_prompt) or _EXPLICIT_HTML_RE.search(user_prompt))
    ):
        ext = "pdf" if _EXPLICIT_PDF_RE.search(user_prompt) else "html"
        content = _strip_code_fences(reply_text)
        filename = _derive_filename(content, ext)
        cleaned_reply = f"Generated **{filename}**."
    else:
        return reply_text, None

    default_theme = (
        "executive"
        if re.search(r"\b(executive|white|light|clean)\b", user_prompt, re.IGNORECASE)
        else "dark"
    )

    try:
        if filename.lower().endswith(".pdf"):
            file_bytes = _render_styled_pdf(
                content, fallback_title=filename, default_theme=default_theme
            )
            mime_type = "application/pdf"
        else:
            file_bytes = content.encode("utf-8")
            mime_type = mimetypes.guess_type(filename)[0] or "text/plain; charset=utf-8"
    except Exception as exc:
        # Never crash the API response if PDF compilation fails
        fallback_msg = f"{cleaned_reply}\n\n*(PDF build warning: {exc})*\n\n{content}".strip()
        return fallback_msg, None

    b64_data = base64.b64encode(file_bytes).decode("ascii")
    if not cleaned_reply:
        cleaned_reply = f"Generated **{filename}** ({len(file_bytes):,} bytes)."

    file_payload = {
        "filename": filename,
        "mime_type": mime_type,
        "base64": b64_data,
        "data_url": f"data:{mime_type};base64,{b64_data}",
        "size_bytes": len(file_bytes),
    }
    return cleaned_reply, file_payload
