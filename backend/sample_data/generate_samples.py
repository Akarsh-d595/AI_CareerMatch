"""Generate sample PDF, DOCX, PNG resumes and sample JSON job listings in sample_data/."""

import json
from pathlib import Path

import docx
from PIL import Image, ImageDraw
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


OUT_DIR = Path(__file__).resolve().parent


def _write_pdf(path: Path, lines: list[str]) -> None:
    c = canvas.Canvas(str(path), pagesize=letter)
    y = 750
    for line in lines:
        c.drawString(50, y, line)
        y -= 16
        if y < 60:
            c.showPage()
            y = 750
    c.save()


def _write_docx(path: Path, lines: list[str]) -> None:
    d = docx.Document()
    for line in lines:
        d.add_paragraph(line)
    d.save(str(path))


def _write_png(path: Path, lines: list[str]) -> None:
    img = Image.new("RGB", (900, 600), color="white")
    draw = ImageDraw.Draw(img)
    y = 30
    for line in lines:
        draw.text((30, y), line, fill="black")
        y += 24
    img.save(str(path))


def main() -> None:
    resume_1 = [
        "Priya Nair",
        "San Francisco, CA | priya.nair@example.com | (415) 555-0142",
        "https://linkedin.com/in/priyanair-dev | https://github.com/priyanair",
        "Professional Summary",
        "Full-Stack & NLP Engineer with 4 years of experience building Python, FastAPI, React, and ML applications.",
        "Technical Skills",
        "Python, TypeScript, ReactJS, FastAPI, PostgreSQL, SQLAlchemy, NLP, Scikit-learn, Docker, Git",
        "Soft Skills",
        "Communication, Collaboration, Problem Solving",
        "Work Experience",
        "Senior Software Engineer - NovaTech AI",
        "Feb 2022 - Present",
        "- Designed resume extraction and semantic ranking services using FastAPI and PostgreSQL.",
        "Software Developer - BlueSky Analytics",
        "Jun 2020 - Jan 2022",
        "- Built React and TypeScript dashboards for talent analytics.",
        "Education",
        "Bachelor of Science in Computer Science, UC Berkeley, 2016 - 2020",
        "Projects",
        "SkillGraph: Open-source skill taxonomy extractor using spaCy",
        "Certifications",
        "AWS Certified Solutions Architect - Amazon Web Services, 2023",
    ]

    resume_2 = [
        "Marcus Chen",
        "Seattle, WA | marcus.chen@example.com | (206) 555-0188",
        "https://github.com/marcuschen-ml",
        "Professional Summary",
        "Machine Learning Engineer with 5 years of experience in PyTorch, Scikit-learn, and cloud deployment.",
        "Technical Skills",
        "Python, Machine Learning, Deep Learning, PyTorch, Scikit-learn, Pandas, NumPy, AWS, Kubernetes, Docker",
        "Work Experience",
        "Machine Learning Engineer - Apex Data",
        "Jan 2020 - Present",
        "- Built recommendation systems using Sentence Transformers and cosine similarity.",
        "Education",
        "Master of Science in Data Science, University of Washington, 2018 - 2020",
    ]

    _write_pdf(OUT_DIR / "sample_resume_priya_nair.pdf", resume_1)
    _write_docx(OUT_DIR / "sample_resume_marcus_chen.docx", resume_2)
    _write_png(OUT_DIR / "sample_resume_scanned_preview.png", resume_1[:12])

    sample_jobs = [
        {
            "title": "Senior Python & NLP Engineer",
            "company": "Vanguard Talent Labs (Sample)",
            "location": "San Francisco, CA",
            "work_mode": "hybrid",
            "required_skills": ["Python", "FastAPI", "PostgreSQL", "Natural Language Processing", "Scikit-learn"],
            "salary_text": "$135,000 - $170,000 / year",
        },
        {
            "title": "Full-Stack TypeScript & React Developer",
            "company": "Northstar Cloud Systems (Sample)",
            "location": "Remote (US)",
            "work_mode": "remote",
            "required_skills": ["TypeScript", "React", "Tailwind CSS", "REST API", "Git"],
            "salary_text": "$115,000 - $145,000 / year",
        },
    ]
    (OUT_DIR / "sample_job_listings.json").write_text(json.dumps(sample_jobs, indent=2), encoding="utf-8")
    print("Generated sample resumes and job listings in", OUT_DIR)


if __name__ == "__main__":
    main()
