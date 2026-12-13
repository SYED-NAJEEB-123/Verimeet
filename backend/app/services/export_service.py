from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.models.meeting import Meeting


class ExportService:
    """Exports an audited VeriMeet meeting report to Markdown or PDF."""

    def to_markdown(self, meeting: Meeting) -> str:
        lines = [
            f"# VeriMeet Audit Report: {meeting.title}",
            f"- **Date:** {meeting.meeting_date.strftime('%Y-%m-%d %H:%M UTC')}",
            f"- **Source:** {meeting.original_filename} ({meeting.source_type})",
            f"- **Duration:** {meeting.duration_seconds:.1f}s",
            "",
        ]
        if meeting.summary:
            lines.extend(
                [
                    "## Executive Summary",
                    meeting.summary.overview,
                    "",
                    f"**Key Topics:** {', '.join(meeting.summary.key_topics)}",
                    "",
                ]
            )

        lines.append("## Audited Decisions")
        for d in meeting.decisions:
            lines.extend(
                [
                    f"### [{d.consensus_label} | Score: {d.consensus_score:.0f}/100] {d.topic}",
                    f"- **Statement:** {d.statement}",
                    f"- **Evidence Quote ({d.timestamp_start:.1f}s):** \"{d.source_quote}\"",
                    f"- **Grounding Score:** {d.grounding_score:.0f}% "
                    f"{'(Possible Hallucination)' if d.possible_hallucination else '(Verified)'}",
                ]
            )
            if d.objections:
                lines.append("- **Objections:**")
                for o in d.objections:
                    lines.append(
                        f"  - [{o.resolution_status.upper()}] {o.speaker} ({o.timestamp_start:.1f}s): \"{o.quote}\""
                    )
            if d.flags:
                for f in d.flags:
                    lines.append(f"- **Cross-Meeting Flag ({f.flag_type}):** {f.explanation}")
            lines.append("")

        lines.append("## Action Items & Commitments")
        for a in meeting.action_items:
            zombie = " | ZOMBIE" if a.is_zombie else ""
            lines.append(
                f"- **{a.task_text}** — Owner: `{a.owner or 'Unassigned'}`, Due: `{a.due_date_text or 'TBD'}`, "
                f"Commitment: `{a.commitment_type} ({a.confidence:.0f}%)`, Grounding: `{a.grounding_score:.0f}%`{zombie}"
            )
        return "\n".join(lines)

    def to_pdf(self, meeting: Meeting) -> bytes:
        buf = BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=letter, title=f"VeriMeet - {meeting.title}")
        styles = getSampleStyleSheet()
        story = []

        story.append(Paragraph(f"VeriMeet Audit Report: {meeting.title}", styles["Title"]))
        story.append(
            Paragraph(
                f"Date: {meeting.meeting_date.strftime('%Y-%m-%d')} | Source: {meeting.original_filename}",
                styles["Normal"],
            )
        )
        story.append(Spacer(1, 12))

        if meeting.summary:
            story.append(Paragraph("Executive Summary", styles["Heading2"]))
            story.append(Paragraph(meeting.summary.overview, styles["Normal"]))
            story.append(Spacer(1, 10))

        story.append(Paragraph("Audited Decisions", styles["Heading2"]))
        for d in meeting.decisions:
            story.append(
                Paragraph(
                    f"<b>[{d.consensus_label} - {d.consensus_score:.0f}/100] {d.topic}</b>: {d.statement}",
                    styles["Normal"],
                )
            )
            story.append(
                Paragraph(
                    f"Evidence ({d.timestamp_start:.1f}s, Grounding {d.grounding_score:.0f}%): \"{d.source_quote}\"",
                    styles["Italic"],
                )
            )
            for o in d.objections:
                story.append(
                    Paragraph(
                        f"&nbsp;&nbsp;- Objection [{o.resolution_status}] {o.speaker}: \"{o.quote}\"",
                        styles["Normal"],
                    )
                )
            story.append(Spacer(1, 6))

        story.append(Paragraph("Action Items", styles["Heading2"]))
        for a in meeting.action_items:
            story.append(
                Paragraph(
                    f"- {a.task_text} (Owner: {a.owner or 'Unassigned'}, Commitment: {a.commitment_type} {a.confidence:.0f}%)",
                    styles["Normal"],
                )
            )

        doc.build(story)
        return buf.getvalue()
