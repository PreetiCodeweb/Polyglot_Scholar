"""Structured PDF and DOCX literature briefs."""

from __future__ import annotations

from pathlib import Path

from packages.polyglot.config import REPORT_DIR, ensure_dirs


def _brief_payload(conversation: dict) -> dict:
    extra = conversation.get("extra") or {}
    assistant = None
    for message in conversation.get("messages", []):
        if message.get("role") == "assistant":
            assistant = message
    assistant_extra = (assistant or {}).get("extra") or extra
    return {
        "title": conversation.get("title", ""),
        "language": conversation.get("user_language", "en"),
        "intent": assistant_extra.get("intent") or extra.get("intent") or "",
        "english_query": assistant_extra.get("english_query") or extra.get("english_query") or "",
        "partial": assistant_extra.get("partial") or extra.get("partial") or False,
        "answer": (assistant or {}).get("content") or "",
        "citations": (assistant or {}).get("citations") or [],
        "verification": assistant_extra.get("verification") or [],
        "comparison_table": assistant_extra.get("comparison_table") or extra.get("comparison_table") or [],
        "source_appendix": assistant_extra.get("source_appendix") or extra.get("source_appendix") or [],
        "papers_used": assistant_extra.get("papers_used") or extra.get("papers_used") or [],
        "messages": conversation.get("messages") or [],
    }


def _escape(value: object) -> str:
    return (
        str(value or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _lines(conversation: dict) -> list[str]:
    payload = _brief_payload(conversation)
    lines = [
        "Polyglot Scholar literature brief",
        f"Session: {payload['title']}",
        f"Language: {payload['language']}",
        f"Intent: {payload['intent']}",
        f"English query: {payload['english_query']}",
    ]
    if payload["partial"]:
        lines.append("Partial translation: at least one paper was not fully translated.")
    lines.extend(["", "Brief", payload["answer"], "", "Citations"])
    for cite in payload["citations"]:
        lines.append(
            f"[{cite.get('id')}] {cite.get('paper_title')} / {cite.get('section')}: {cite.get('quote', '')[:240]}"
        )
    lines.extend(["", "Comparison table"])
    for row in payload["comparison_table"]:
        lines.append(
            f"{row.get('paper')} | {row.get('original_language')} | {row.get('year')} | "
            f"{row.get('method')} | {row.get('dataset')} | {row.get('metric')} | {row.get('limitation')}"
        )
    lines.extend(["", "Verifier"])
    for item in payload["verification"]:
        lines.append(f"{item.get('status')}: {item.get('claim')}")
    lines.extend(["", "Papers used"])
    for paper in payload["papers_used"]:
        lines.append(
            f"{paper.get('original_title') or paper.get('title')} | {paper.get('language')} | "
            f"{paper.get('translation_status')}"
        )
    lines.extend(["", "Source appendix"])
    for row in payload["source_appendix"]:
        lines.append(
            f"{row.get('original_title')} | {row.get('english_title')} | {row.get('language')} | "
            f"{row.get('link')} | {row.get('oa_status')}"
        )
    return lines


def export_pdf(conversation: dict, report_id: str) -> Path:
    ensure_dirs()
    path = REPORT_DIR / f"{report_id}.pdf"
    payload = _brief_payload(conversation)
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

        styles = getSampleStyleSheet()
        body = styles["BodyText"]
        body.fontSize = 9
        body.leading = 12
        doc = SimpleDocTemplate(str(path), pagesize=letter, leftMargin=36, rightMargin=36, topMargin=36, bottomMargin=36)
        story = [
            Paragraph("Polyglot Scholar literature brief", styles["Title"]),
            Paragraph(_escape(f"Session: {payload['title']}"), body),
            Paragraph(_escape(f"Language: {payload['language']}"), body),
            Paragraph(_escape(f"Intent: {payload['intent']}"), body),
            Paragraph(_escape(f"English query: {payload['english_query']}"), body),
        ]
        if payload["partial"]:
            story.append(Paragraph("Partial translation: at least one paper was not fully translated.", body))
        story.extend([Spacer(1, 10), Paragraph("Brief", styles["Heading2"])])
        for para in (payload["answer"] or "").split("\n"):
            story.append(Paragraph(_escape(para) or " ", body))
            story.append(Spacer(1, 4))
        story.append(Paragraph("Citations", styles["Heading2"]))
        for cite in payload["citations"]:
            story.append(
                Paragraph(
                    _escape(
                        f"[{cite.get('id')}] {cite.get('paper_title')} / {cite.get('section')}: {cite.get('quote', '')[:300]}"
                    ),
                    body,
                )
            )
        story.append(Paragraph("Comparison table", styles["Heading2"]))
        header = ["Paper", "Language", "Year", "Method", "Dataset", "Metric", "Limitation"]
        table_data = [[Paragraph(_escape(col), body) for col in header]]
        for row in payload["comparison_table"]:
            table_data.append(
                [
                    Paragraph(_escape(row.get("paper")), body),
                    Paragraph(_escape(row.get("original_language")), body),
                    Paragraph(_escape(row.get("year")), body),
                    Paragraph(_escape(row.get("method")), body),
                    Paragraph(_escape(row.get("dataset")), body),
                    Paragraph(_escape(row.get("metric")), body),
                    Paragraph(_escape(row.get("limitation")), body),
                ]
            )
        table = Table(table_data, colWidths=[70, 50, 36, 90, 90, 70, 90])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#efe6d6")),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#ddd2c2")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(table)
        story.append(Paragraph("Verifier", styles["Heading2"]))
        for item in payload["verification"]:
            story.append(Paragraph(_escape(f"{item.get('status')}: {item.get('claim')}"), body))
        story.append(Paragraph("Papers used", styles["Heading2"]))
        for paper in payload["papers_used"]:
            story.append(
                Paragraph(
                    _escape(
                        f"{paper.get('original_title') or paper.get('title')} | {paper.get('english_title') or ''} | "
                        f"{paper.get('language')} | {paper.get('translation_status')}"
                    ),
                    body,
                )
            )
        story.append(Paragraph("Source appendix", styles["Heading2"]))
        for row in payload["source_appendix"]:
            story.append(
                Paragraph(
                    _escape(
                        f"{row.get('original_title')} | {row.get('english_title')} | {row.get('language')} | "
                        f"{row.get('link')} | OA {row.get('oa_status')}"
                    ),
                    body,
                )
            )
        doc.build(story)
        return path
    except Exception:
        import pymupdf

        doc = pymupdf.open()
        page = doc.new_page()
        page.insert_textbox(pymupdf.Rect(40, 40, 560, 760), "\n".join(_lines(conversation)), fontsize=9)
        doc.save(str(path))
        doc.close()
        return path


def export_docx(conversation: dict, report_id: str) -> Path:
    ensure_dirs()
    path = REPORT_DIR / f"{report_id}.docx"
    from docx import Document

    payload = _brief_payload(conversation)
    doc = Document()
    doc.add_heading("Polyglot Scholar literature brief", level=1)
    doc.add_paragraph(f"Session: {payload['title']}")
    doc.add_paragraph(f"Language: {payload['language']}")
    doc.add_paragraph(f"Intent: {payload['intent']}")
    doc.add_paragraph(f"English query: {payload['english_query']}")
    if payload["partial"]:
        doc.add_paragraph("Partial translation: at least one paper was not fully translated.")
    doc.add_heading("Brief", level=2)
    doc.add_paragraph(payload["answer"])
    doc.add_heading("Citations", level=2)
    for cite in payload["citations"]:
        doc.add_paragraph(
            f"[{cite.get('id')}] {cite.get('paper_title')} / {cite.get('section')}: {cite.get('quote', '')[:300]}",
            style="List Bullet",
        )
    doc.add_heading("Comparison table", level=2)
    table = doc.add_table(rows=1, cols=7)
    headers = ["Paper", "Language", "Year", "Method", "Dataset", "Metric", "Limitation"]
    for idx, header in enumerate(headers):
        table.rows[0].cells[idx].text = header
    for row in payload["comparison_table"]:
        cells = table.add_row().cells
        values = [
            row.get("paper") or "",
            row.get("original_language") or "",
            str(row.get("year") or ""),
            row.get("method") or "",
            row.get("dataset") or "",
            row.get("metric") or "",
            row.get("limitation") or "",
        ]
        for idx, value in enumerate(values):
            cells[idx].text = str(value)[:300]
    doc.add_heading("Verifier", level=2)
    for item in payload["verification"]:
        doc.add_paragraph(f"{item.get('status')}: {item.get('claim')}", style="List Bullet")
    doc.add_heading("Papers used", level=2)
    for paper in payload["papers_used"]:
        doc.add_paragraph(
            f"{paper.get('original_title') or paper.get('title')} / {paper.get('english_title') or ''} "
            f"({paper.get('language')}, {paper.get('translation_status')})",
            style="List Bullet",
        )
    doc.add_heading("Source appendix", level=2)
    for row in payload["source_appendix"]:
        doc.add_paragraph(
            f"{row.get('original_title')} / {row.get('english_title')} / {row.get('language')} / "
            f"{row.get('link')} / OA: {row.get('oa_status')}",
            style="List Bullet",
        )
    doc.save(str(path))
    return path


def export_report(conversation: dict, report_id: str, kind: str) -> Path:
    if kind == "docx":
        return export_docx(conversation, report_id)
    return export_pdf(conversation, report_id)
