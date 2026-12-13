from io import BytesIO
from xml.sax.saxutils import escape as xml_escape
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.prompts import load_prompt
from app.models.meeting import Meeting
from app.models.minutes import MinutesOfMeeting
from app.providers.factory import get_llm_provider
from app.providers.llm_base import LLMProvider
from app.schemas.minutes import (
    MinutesActionItem,
    MinutesContent,
    MinutesDecisionItem,
    MinutesLLMPayload,
)
from app.services.commitment_tracker_service import CommitmentTrackerService
from app.services.extraction_service import format_segments_for_prompt


def _format_duration(seconds: float) -> str:
    if not seconds or seconds <= 0:
        return "Not mentioned"
    total = int(round(seconds))
    mins, secs = divmod(total, 60)
    hours, mins = divmod(mins, 60)
    if hours:
        return f"{hours}h {mins}m {secs}s"
    return f"{mins}m {secs}s"


def _consensus_assessment(label: str, unresolved_count: int) -> str:
    upper = (label or "IMPLICIT").upper()
    if upper == "EXPLICIT":
        return "Genuine agreement (EXPLICIT)"
    if upper == "IMPLICIT":
        return "Implicit agreement — limited explicit sign-off (IMPLICIT)"
    if upper == "FALSE_CONSENSUS":
        return f"Superficial agreement — FALSE CONSENSUS ({unresolved_count} unresolved objection(s))"
    if upper == "CONTESTED":
        return f"No agreement — CONTESTED ({unresolved_count} unresolved objection(s))"
    return upper


class MinutesService:
    """Generates structured Minutes of Meeting (MoM) JSON and renders clean PDF/DOCX documents."""

    def __init__(self, llm: LLMProvider | None = None):
        self.llm = llm or get_llm_provider()

    async def generate_minutes(
        self, db: AsyncSession, meeting: Meeting
    ) -> MinutesOfMeeting:
        if not meeting.segments:
            raise ValueError("Meeting has no transcript segments to generate minutes from")

        # Ensure Commitment Tracker items exist for this meeting
        if not meeting.commitments:
            await CommitmentTrackerService(llm=self.llm).extract_commitments(
                db, meeting, replace_existing=False
            )
            await db.flush()
            await db.refresh(meeting, attribute_names=["commitments"])

        speakers: list[str] = []
        for seg in meeting.segments:
            spk = (seg.speaker or "").strip()
            if spk and spk not in speakers:
                speakers.append(spk)

        date_str = (
            meeting.meeting_date.strftime("%Y-%m-%d %H:%M UTC")
            if meeting.meeting_date
            else "Not mentioned"
        )
        duration_str = _format_duration(meeting.duration_seconds)

        prompt = load_prompt(
            "minutes_generation_v1.md",
            title=meeting.title,
            date=date_str,
            duration=duration_str,
            attendees_hint=", ".join(speakers) if speakers else "Not mentioned",
            transcript=format_segments_for_prompt(meeting.segments),
        )
        llm_res = await self.llm.generate_json(prompt, MinutesLLMPayload, retries=2)

        # Grounded decisions tagged with Consensus Integrity result
        decisions_out: list[MinutesDecisionItem] = []
        for d in meeting.decisions:
            unresolved = sum(1 for o in d.objections if o.resolution_status == "ignored")
            decisions_out.append(
                MinutesDecisionItem(
                    statement=d.statement,
                    consensus_label=d.consensus_label,
                    consensus_assessment=_consensus_assessment(d.consensus_label, unresolved),
                    consensus_score=round(float(d.consensus_score), 1),
                )
            )

        # Action items sourced from the Commitment Tracker
        actions_out: list[MinutesActionItem] = []
        for c in meeting.commitments:
            actions_out.append(
                MinutesActionItem(
                    task=c.task,
                    owner=c.owner.strip() if c.owner and c.owner.strip() else "Not mentioned",
                    deadline=c.deadline.strip() if c.deadline and c.deadline.strip() else "Not mentioned",
                    clarity_score=round(float(c.clarity_score), 1),
                )
            )

        attendees = [a.strip() for a in llm_res.attendees if a.strip()] or speakers or ["Not mentioned"]
        open_issues = [i.strip() for i in llm_res.open_issues if i.strip()] or ["Not mentioned"]
        next_date = (llm_res.next_meeting_date or "").strip() or "Not mentioned"

        content = MinutesContent(
            title=meeting.title,
            date=date_str,
            duration=duration_str,
            attendees=attendees,
            agenda_topics=llm_res.agenda_topics,
            decisions=decisions_out,
            action_items=actions_out,
            open_issues=open_issues,
            next_meeting_date=next_date,
        )

        existing = (
            await db.execute(
                select(MinutesOfMeeting).where(MinutesOfMeeting.meeting_id == meeting.id)
            )
        ).scalar_one_or_none()
        if existing:
            existing.content = content.model_dump()
            record = existing
        else:
            record = MinutesOfMeeting(meeting_id=meeting.id, content=content.model_dump())
            db.add(record)

        await db.flush()
        await db.refresh(record)
        return record

    def render_pdf(self, content: MinutesContent) -> bytes:
        buf = BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=letter,
            leftMargin=48,
            rightMargin=48,
            topMargin=48,
            bottomMargin=48,
            title=f"Minutes of Meeting - {content.title}",
        )
        styles = getSampleStyleSheet()
        h2 = ParagraphStyle(
            "MoMH2",
            parent=styles["Heading2"],
            spaceBefore=12,
            spaceAfter=6,
            textColor=colors.HexColor("#111318"),
        )
        body = ParagraphStyle(
            "MoMBody",
            parent=styles["Normal"],
            fontSize=9.5,
            leading=13.5,
            textColor=colors.HexColor("#1F2937"),
        )
        cell_style = ParagraphStyle("MoMCell", parent=body, fontSize=8.5, leading=11.5)

        story = [
            Paragraph(f"Minutes of Meeting: {xml_escape(content.title)}", styles["Title"]),
            Spacer(1, 6),
        ]

        meta_table = Table(
            [
                [Paragraph("<b>Date</b>", cell_style), Paragraph(xml_escape(content.date), cell_style),
                 Paragraph("<b>Duration</b>", cell_style), Paragraph(xml_escape(content.duration), cell_style)],
                [Paragraph("<b>Attendees</b>", cell_style), Paragraph(xml_escape(", ".join(content.attendees)), cell_style),
                 Paragraph("<b>Next Meeting</b>", cell_style), Paragraph(xml_escape(content.next_meeting_date), cell_style)],
            ],
            colWidths=[70, 195, 80, 170],
        )
        meta_table.setStyle(
            TableStyle(
                [
                    ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#CBD5E1")),
                    ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F8FAFC")),
                    ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F8FAFC")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.extend([meta_table, Spacer(1, 10)])

        story.append(Paragraph("1. Agenda &amp; Key Discussion Points", h2))
        if not content.agenda_topics:
            story.append(Paragraph("Not mentioned.", body))
        else:
            for item in content.agenda_topics:
                story.append(
                    Paragraph(
                        f"<b>[{xml_escape(item.timestamp)}] {xml_escape(item.topic)}</b>",
                        body,
                    )
                )
                for pt in item.discussion_points:
                    story.append(Paragraph(f"&nbsp;&nbsp;&bull; {xml_escape(pt)}", body))
                story.append(Spacer(1, 4))

        story.append(Paragraph("2. Decisions &amp; Consensus Integrity", h2))
        if not content.decisions:
            story.append(Paragraph("Not mentioned.", body))
        else:
            dec_rows = [[
                Paragraph("<b>Decision</b>", cell_style),
                Paragraph("<b>Consensus Integrity</b>", cell_style),
                Paragraph("<b>Score</b>", cell_style),
            ]]
            for d in content.decisions:
                dec_rows.append([
                    Paragraph(xml_escape(d.statement), cell_style),
                    Paragraph(xml_escape(d.consensus_assessment), cell_style),
                    Paragraph(f"{d.consensus_score:.0f}/100", cell_style),
                ])
            dec_table = Table(dec_rows, colWidths=[260, 195, 60])
            dec_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111318")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#CBD5E1")),
                        ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("PADDING", (0, 0), (-1, -1), 6),
                    ]
                )
            )
            story.append(dec_table)

        story.append(Paragraph("3. Action Items (Commitment Tracker)", h2))
        if not content.action_items:
            story.append(Paragraph("Not mentioned.", body))
        else:
            act_rows = [[
                Paragraph("<b>Action Item</b>", cell_style),
                Paragraph("<b>Owner</b>", cell_style),
                Paragraph("<b>Deadline</b>", cell_style),
                Paragraph("<b>Clarity</b>", cell_style),
            ]]
            for a in content.action_items:
                act_rows.append([
                    Paragraph(xml_escape(a.task), cell_style),
                    Paragraph(xml_escape(a.owner), cell_style),
                    Paragraph(xml_escape(a.deadline), cell_style),
                    Paragraph(f"{a.clarity_score:.0f}/100", cell_style),
                ])
            act_table = Table(act_rows, colWidths=[250, 95, 110, 60])
            act_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111318")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#CBD5E1")),
                        ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("PADDING", (0, 0), (-1, -1), 6),
                    ]
                )
            )
            story.append(act_table)

        story.append(Paragraph("4. Open Issues &amp; Next Meeting", h2))
        for issue in content.open_issues:
            story.append(Paragraph(f"&bull; {xml_escape(issue)}", body))
        story.append(Spacer(1, 4))
        story.append(
            Paragraph(
                f"<b>Next Meeting Date:</b> {xml_escape(content.next_meeting_date)}",
                body,
            )
        )

        doc.build(story)
        return buf.getvalue()

    def render_docx(self, content: MinutesContent) -> bytes:
        doc = Document()
        title_p = doc.add_heading(f"Minutes of Meeting: {content.title}", level=0)
        for run in title_p.runs:
            run.font.color.rgb = RGBColor(17, 19, 24)

        meta = doc.add_table(rows=2, cols=4)
        meta.style = "Table Grid"
        cells = [
            ("Date", content.date, "Duration", content.duration),
            ("Attendees", ", ".join(content.attendees), "Next Meeting", content.next_meeting_date),
        ]
        for r_idx, row_vals in enumerate(cells):
            row = meta.rows[r_idx]
            for c_idx, val in enumerate(row_vals):
                p = row.cells[c_idx].paragraphs[0]
                run = p.add_run(val)
                run.font.size = Pt(9.5)
                if c_idx in (0, 2):
                    run.bold = True

        doc.add_heading("1. Agenda & Key Discussion Points", level=1)
        if not content.agenda_topics:
            doc.add_paragraph("Not mentioned.")
        else:
            for item in content.agenda_topics:
                p = doc.add_paragraph()
                r = p.add_run(f"[{item.timestamp}] {item.topic}")
                r.bold = True
                for pt in item.discussion_points:
                    doc.add_paragraph(pt, style="List Bullet")

        doc.add_heading("2. Decisions & Consensus Integrity", level=1)
        if not content.decisions:
            doc.add_paragraph("Not mentioned.")
        else:
            dt = doc.add_table(rows=1, cols=3)
            dt.style = "Table Grid"
            hdr = dt.rows[0].cells
            hdr[0].text = "Decision"
            hdr[1].text = "Consensus Integrity"
            hdr[2].text = "Score"
            for d in content.decisions:
                r = dt.add_row().cells
                r[0].text = d.statement
                r[1].text = d.consensus_assessment
                r[2].text = f"{d.consensus_score:.0f}/100"

        doc.add_heading("3. Action Items (Commitment Tracker)", level=1)
        if not content.action_items:
            doc.add_paragraph("Not mentioned.")
        else:
            at = doc.add_table(rows=1, cols=4)
            at.style = "Table Grid"
            hdr = at.rows[0].cells
            hdr[0].text = "Action Item"
            hdr[1].text = "Owner"
            hdr[2].text = "Deadline"
            hdr[3].text = "Clarity"
            for a in content.action_items:
                r = at.add_row().cells
                r[0].text = a.task
                r[1].text = a.owner
                r[2].text = a.deadline
                r[3].text = f"{a.clarity_score:.0f}/100"

        doc.add_heading("4. Open Issues & Next Meeting", level=1)
        for issue in content.open_issues:
            doc.add_paragraph(issue, style="List Bullet")
        nm = doc.add_paragraph()
        nm_label = nm.add_run("Next Meeting Date: ")
        nm_label.bold = True
        nm.add_run(content.next_meeting_date)

        for section in doc.sections:
            section.top_margin = Inches(0.75)
            section.bottom_margin = Inches(0.75)
            section.left_margin = Inches(0.75)
            section.right_margin = Inches(0.75)

        out = BytesIO()
        doc.save(out)
        return out.getvalue()
