import csv
import io
from typing import Optional

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.db.models import CandidateJobMatch, CandidateProfile


def export_candidates_csv(candidates: list[CandidateProfile]) -> bytes:
    """Export candidate records as UTF-8 CSV bytes."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Candidate ID",
            "Full Name",
            "Email",
            "Phone",
            "Location",
            "Headline",
            "Experience (Years)",
            "Hiring Stage",
            "Skills",
            "Education",
            "Created At",
        ]
    )
    for c in candidates:
        skills_str = ", ".join(s.canonical_name for s in (c.skills or []))
        edu_str = "; ".join(
            f"{e.degree or 'Degree'} - {e.institution}" for e in (c.education or [])
        )
        writer.writerow(
            [
                c.id,
                c.full_name,
                c.email or "",
                c.phone or "",
                c.location or "",
                c.headline or "",
                c.total_experience_years if c.total_experience_years is not None else "Unknown",
                c.hiring_stage,
                skills_str,
                edu_str,
                c.created_at.isoformat() if c.created_at else "",
            ]
        )
    return buf.getvalue().encode("utf-8-sig")


def export_candidates_excel(candidates: list[CandidateProfile]) -> bytes:
    """Export candidate records as an Excel (.xlsx) workbook."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Candidates"

    headers = [
        "Candidate ID",
        "Full Name",
        "Email",
        "Phone",
        "Location",
        "Headline",
        "Experience (Years)",
        "Hiring Stage",
        "Skills",
        "Education",
        "LinkedIn",
        "GitHub",
    ]
    ws.append(headers)
    header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font

    for c in candidates:
        skills_str = ", ".join(s.canonical_name for s in (c.skills or []))
        edu_str = "; ".join(
            f"{e.degree or 'Degree'} - {e.institution}" for e in (c.education or [])
        )
        ws.append(
            [
                c.id,
                c.full_name,
                c.email or "",
                c.phone or "",
                c.location or "",
                c.headline or "",
                c.total_experience_years if c.total_experience_years is not None else "Unknown",
                c.hiring_stage,
                skills_str,
                edu_str,
                c.linkedin_url or "",
                c.github_url or "",
            ]
        )

    for col in ws.columns:
        max_len = max((len(str(cell.value or "")) for cell in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 48)

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def generate_candidate_pdf_report(
    candidate: CandidateProfile,
    matches: Optional[list[CandidateJobMatch]] = None,
) -> bytes:
    """Generate a structured PDF candidate screening report using ReportLab."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, title=f"Candidate Report - {candidate.full_name}")
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph(f"AI CareerMatch — Candidate Evaluation Report", styles["Title"]))
    story.append(Spacer(1, 8))
    story.append(Paragraph(f"<b>Candidate:</b> {candidate.full_name}", styles["Heading2"]))
    story.append(
        Paragraph(
            f"<b>Stage:</b> {candidate.hiring_stage.title()} &nbsp;|&nbsp; "
            f"<b>Experience:</b> {candidate.total_experience_years if candidate.total_experience_years is not None else 'Unknown'} years &nbsp;|&nbsp; "
            f"<b>Location:</b> {candidate.location or 'Not specified'}",
            styles["Normal"],
        )
    )
    story.append(
        Paragraph(
            f"<b>Email:</b> {candidate.email or 'Unknown'} &nbsp;|&nbsp; "
            f"<b>Phone:</b> {candidate.phone or 'Unknown'}",
            styles["Normal"],
        )
    )
    story.append(Spacer(1, 10))

    if candidate.summary:
        story.append(Paragraph("Professional Summary", styles["Heading3"]))
        story.append(Paragraph(candidate.summary.replace("\n", "<br/>"), styles["Normal"]))
        story.append(Spacer(1, 8))

    story.append(Paragraph("Extracted Skills", styles["Heading3"]))
    skills_txt = ", ".join(f"{s.canonical_name} ({s.category})" for s in (candidate.skills or [])) or "None extracted"
    story.append(Paragraph(skills_txt, styles["Normal"]))
    story.append(Spacer(1, 8))

    story.append(Paragraph("Work Experience", styles["Heading3"]))
    if candidate.work_experience:
        for exp in candidate.work_experience:
            story.append(
                Paragraph(
                    f"<b>{exp.job_title}</b> — {exp.company_name} "
                    f"({exp.start_date or '?'} to {exp.end_date or '?'})",
                    styles["Normal"],
                )
            )
            if exp.description:
                story.append(Paragraph(exp.description.replace("\n", "<br/>"), styles["Normal"]))
            story.append(Spacer(1, 4))
    else:
        story.append(Paragraph("No structured work experience extracted.", styles["Normal"]))
    story.append(Spacer(1, 8))

    story.append(Paragraph("Education", styles["Heading3"]))
    if candidate.education:
        for edu in candidate.education:
            story.append(
                Paragraph(
                    f"<b>{edu.degree or 'Degree'}</b> {edu.field_of_study or ''} — {edu.institution} "
                    f"({edu.end_year or 'Year unknown'})",
                    styles["Normal"],
                )
            )
    else:
        story.append(Paragraph("No structured education extracted.", styles["Normal"]))
    story.append(Spacer(1, 10))

    if matches:
        story.append(Paragraph("Job Compatibility Assessments", styles["Heading3"]))
        for m in matches[:5]:
            story.append(
                Paragraph(
                    f"<b>Score:</b> {m.overall_score:.1f}% ({m.category}) — {m.explanation}",
                    styles["Normal"],
                )
            )
            story.append(Spacer(1, 4))

    story.append(Spacer(1, 12))
    story.append(
        Paragraph(
            "<i>Disclaimer: Automated compatibility scores measure alignment with stated job requirements "
            "and do not represent hiring probability. All hiring decisions remain under human review.</i>",
            styles["Italic"],
        )
    )

    doc.build(story)
    return buf.getvalue()
