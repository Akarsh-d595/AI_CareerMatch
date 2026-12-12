from datetime import datetime, timedelta, timezone
import hashlib
import secrets

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.models import (
    CandidateProfile,
    JobDescription,
    JobListing,
    JobSource,
    NotificationPreference,
    RecruiterProfile,
    SkillDictionary,
    User,
)


SKILL_SEED_DATA: list[tuple[str, str, list[str]]] = [
    # 1. Programming Languages
    ("Python", "Programming Languages", ["python3", "py", "python 3"]),
    ("JavaScript", "Programming Languages", ["js", "ecmascript", "es6", "es2015"]),
    ("TypeScript", "Programming Languages", ["ts"]),
    ("Java", "Programming Languages", ["java 17", "java 11", "jdk", "j2ee"]),
    ("C++", "Programming Languages", ["cpp", "c plus plus"]),
    ("C#", "Programming Languages", ["csharp", "c sharp", ".net core"]),
    ("Go", "Programming Languages", ["golang"]),
    ("Rust", "Programming Languages", ["rust-lang"]),
    ("SQL", "Programming Languages", ["structured query language", "tsql", "pl/sql"]),
    ("R", "Programming Languages", ["r-lang", "rstudio"]),
    ("Scala", "Programming Languages", []),
    ("Kotlin", "Programming Languages", []),
    ("Swift", "Programming Languages", []),
    ("PHP", "Programming Languages", []),
    # 2. Frontend Development
    ("React", "Frontend Development", ["reactjs", "react.js", "react 18"]),
    ("Next.js", "Frontend Development", ["nextjs", "next"]),
    ("Vue.js", "Frontend Development", ["vue", "vuejs"]),
    ("Angular", "Frontend Development", ["angularjs", "angular.js"]),
    ("HTML5", "Frontend Development", ["html"]),
    ("CSS3", "Frontend Development", ["css", "scss", "sass"]),
    ("Tailwind CSS", "Frontend Development", ["tailwindcss", "tailwind"]),
    ("Redux", "Frontend Development", ["redux toolkit", "rtk"]),
    ("Vite", "Frontend Development", ["vitejs"]),
    ("shadcn/ui", "Frontend Development", ["shadcn", "radix ui"]),
    # 3. Backend Development
    ("FastAPI", "Backend Development", ["fast api"]),
    ("Django", "Backend Development", ["django rest framework", "drf"]),
    ("Flask", "Backend Development", []),
    ("Node.js", "Backend Development", ["nodejs", "node"]),
    ("Express.js", "Backend Development", ["express", "expressjs"]),
    ("Spring Boot", "Backend Development", ["spring", "spring framework"]),
    ("ASP.NET Core", "Backend Development", ["asp.net", "dotnet"]),
    ("GraphQL", "Backend Development", ["apollo graphql"]),
    ("REST API", "Backend Development", ["restful", "rest apis", "rest"]),
    ("Microservices", "Backend Development", ["microservice architecture"]),
    # 4. Databases
    ("PostgreSQL", "Databases", ["postgres", "psql", "pg"]),
    ("MySQL", "Databases", ["mariadb"]),
    ("MongoDB", "Databases", ["mongo"]),
    ("Redis", "Databases", ["redis cache"]),
    ("SQLite", "Databases", []),
    ("Elasticsearch", "Databases", ["elastic search", "opensearch"]),
    ("SQLAlchemy", "Databases", ["alembic"]),
    ("DynamoDB", "Databases", ["aws dynamodb"]),
    # 5. Cloud Computing
    ("AWS", "Cloud Computing", ["amazon web services", "ec2", "s3", "lambda", "rds"]),
    ("Google Cloud Platform", "Cloud Computing", ["gcp", "google cloud", "bigquery"]),
    ("Microsoft Azure", "Cloud Computing", ["azure", "azure cloud"]),
    ("Serverless", "Cloud Computing", ["aws lambda", "cloud functions"]),
    # 6. DevOps
    ("Docker", "DevOps", ["dockerfile", "docker compose", "containers"]),
    ("Kubernetes", "DevOps", ["k8s", "helm"]),
    ("CI/CD", "DevOps", ["github actions", "gitlab ci", "jenkins", "circleci"]),
    ("Terraform", "DevOps", ["iac", "infrastructure as code"]),
    ("Linux", "DevOps", ["ubuntu", "bash", "shell scripting"]),
    ("Nginx", "DevOps", ["reverse proxy"]),
    ("Prometheus", "DevOps", ["grafana", "observability"]),
    # 7. Artificial Intelligence
    ("Natural Language Processing", "Artificial Intelligence", ["nlp", "text mining", "named entity recognition", "ner"]),
    ("Large Language Models", "Artificial Intelligence", ["llm", "llms", "generative ai", "genai", "rag"]),
    ("Computer Vision", "Artificial Intelligence", ["cv", "opencv", "ocr", "tesseract"]),
    ("Prompt Engineering", "Artificial Intelligence", ["prompt design"]),
    ("LangChain", "Artificial Intelligence", ["llamaindex"]),
    # 8. Machine Learning
    ("Machine Learning", "Machine Learning", ["ml", "predictive modeling"]),
    ("Deep Learning", "Machine Learning", ["dl", "neural networks"]),
    ("Scikit-learn", "Machine Learning", ["sklearn", "scikit learn"]),
    ("PyTorch", "Machine Learning", ["torch"]),
    ("TensorFlow", "Machine Learning", ["tf", "keras"]),
    ("XGBoost", "Machine Learning", ["lightgbm", "gradient boosting"]),
    ("Sentence Transformers", "Machine Learning", ["embeddings", "hugging face", "huggingface", "transformers"]),
    ("spaCy", "Machine Learning", ["spacy nlp"]),
    ("NLTK", "Machine Learning", []),
    # 9. Data Science
    ("Pandas", "Data Science", ["dataframe"]),
    ("NumPy", "Data Science", ["numerical python"]),
    ("Data Analysis", "Data Science", ["eda", "exploratory data analysis", "analytics"]),
    ("Data Visualization", "Data Science", ["matplotlib", "seaborn", "plotly", "recharts", "power bi", "tableau"]),
    ("Statistics", "Data Science", ["statistical modeling", "a/b testing", "hypothesis testing"]),
    ("Apache Spark", "Data Science", ["pyspark", "spark"]),
    ("ETL", "Data Science", ["data pipelines", "airflow", "apache airflow"]),
    # 10. Cybersecurity
    ("Application Security", "Cybersecurity", ["appsec", "owasp", "owasp top 10"]),
    ("Authentication & Authorization", "Cybersecurity", ["oauth2", "jwt", "rbac", "sso", "saml"]),
    ("Penetration Testing", "Cybersecurity", ["pentesting", "vulnerability assessment"]),
    ("Cryptography", "Cybersecurity", ["tls", "ssl", "encryption"]),
    ("Network Security", "Cybersecurity", ["firewall", "siem", "zero trust"]),
    # 11. Testing
    ("Pytest", "Testing", ["unit testing", "python testing"]),
    ("Jest", "Testing", ["vitest", "react testing library"]),
    ("Playwright", "Testing", ["cypress", "selenium", "e2e testing"]),
    ("Test Automation", "Testing", ["qa automation", "tdd", "integration testing"]),
    # 12. Tools and Frameworks
    ("Git", "Tools and Frameworks", ["github", "gitlab", "bitbucket"]),
    ("Pydantic", "Tools and Frameworks", ["pydantic v2"]),
    ("Pandas", "Data Science", []),
    ("Jira", "Tools and Frameworks", ["confluence", "agile", "scrum"]),
    ("Postman", "Tools and Frameworks", ["swagger", "openapi"]),
    ("Figma", "Tools and Frameworks", ["ui/ux", "wireframing"]),
    # 13. Soft Skills
    ("Communication", "Soft Skills", ["written communication", "verbal communication", "stakeholder communication"]),
    ("Leadership", "Soft Skills", ["team lead", "mentoring", "mentorship"]),
    ("Problem Solving", "Soft Skills", ["analytical thinking", "critical thinking", "troubleshooting"]),
    ("Collaboration", "Soft Skills", ["teamwork", "cross-functional", "cross functional"]),
    ("Project Management", "Soft Skills", ["time management", "agile delivery"]),
    ("Adaptability", "Soft Skills", ["fast learner", "continuous learning"]),
]


DEMO_JOBS = [
    {
        "external_id": "demo-001",
        "title": "Senior Python & NLP Engineer",
        "company": "Vanguard Talent Labs (Sample)",
        "description": (
            "Build scalable document parsing, semantic search, and candidate matching pipelines "
            "using Python, FastAPI, PostgreSQL, spaCy, Scikit-learn, and Sentence Transformers. "
            "Collaborate with product engineers to design transparent scoring APIs and automated workflows."
        ),
        "required_skills": ["Python", "FastAPI", "PostgreSQL", "Natural Language Processing", "Scikit-learn", "SQLAlchemy"],
        "preferred_skills": ["Sentence Transformers", "spaCy", "Docker", "Pytest", "Redis"],
        "min_experience_years": 3.0,
        "experience_text": "3+ years in Python backend and NLP engineering",
        "education_requirement": "Bachelor's degree in Computer Science, Engineering, or equivalent experience",
        "location": "San Francisco, CA",
        "work_mode": "hybrid",
        "salary_min": 135000,
        "salary_max": 170000,
        "salary_currency": "USD",
        "salary_text": "$135,000 - $170,000 / year",
        "employment_type": "Full-time",
        "application_url": "https://example.com/careers/senior-python-nlp-engineer",
    },
    {
        "external_id": "demo-002",
        "title": "Full-Stack TypeScript & React Developer",
        "company": "Northstar Cloud Systems (Sample)",
        "description": (
            "Design modern SaaS dashboards and interactive analytics interfaces in React, TypeScript, "
            "Tailwind CSS, and Vite. Integrate REST APIs, role-based access control, and real-time job alerts."
        ),
        "required_skills": ["TypeScript", "React", "Tailwind CSS", "REST API", "Git"],
        "preferred_skills": ["Vite", "Node.js", "PostgreSQL", "Docker", "Jest"],
        "min_experience_years": 2.0,
        "experience_text": "2+ years building production React + TypeScript web applications",
        "education_requirement": "Bachelor's degree in Computer Science or related field",
        "location": "Remote (US)",
        "work_mode": "remote",
        "salary_min": 115000,
        "salary_max": 145000,
        "salary_currency": "USD",
        "salary_text": "$115,000 - $145,000 / year",
        "employment_type": "Full-time",
        "application_url": "https://example.com/careers/fullstack-typescript-react",
    },
    {
        "external_id": "demo-003",
        "title": "Machine Learning Engineer - Recommendation Systems",
        "company": "Meridian DataWorks (Sample)",
        "description": (
            "Develop hybrid retrieval and ranking pipelines combining TF-IDF, cosine similarity, "
            "and transformer embeddings on CPU/GPU clusters. Strong Python, Scikit-learn, and PyTorch skills required."
        ),
        "required_skills": ["Python", "Machine Learning", "Scikit-learn", "PyTorch", "Pandas", "NumPy"],
        "preferred_skills": ["Sentence Transformers", "FastAPI", "Docker", "Kubernetes", "PostgreSQL"],
        "min_experience_years": 3.0,
        "experience_text": "3+ years in applied ML / recommendation engines",
        "education_requirement": "Master's or Bachelor's in CS, Statistics, or Machine Learning",
        "location": "New York, NY",
        "work_mode": "hybrid",
        "salary_min": 150000,
        "salary_max": 185000,
        "salary_currency": "USD",
        "salary_text": "$150,000 - $185,000 / year",
        "employment_type": "Full-time",
        "application_url": "https://example.com/careers/ml-engineer-recsys",
    },
    {
        "external_id": "demo-004",
        "title": "Junior Backend Python Engineer",
        "company": "Harborline FinTech (Sample)",
        "description": (
            "Work with our platform team to maintain REST APIs, PostgreSQL schemas, and automated test suites. "
            "Great opportunity for early-career engineers passionate about clean code and security."
        ),
        "required_skills": ["Python", "SQL", "REST API", "Git", "Pytest"],
        "preferred_skills": ["FastAPI", "PostgreSQL", "Docker", "Linux"],
        "min_experience_years": 0.5,
        "experience_text": "0-2 years of backend development experience",
        "education_requirement": "Bachelor's degree or coding bootcamp equivalent",
        "location": "Austin, TX",
        "work_mode": "onsite",
        "salary_min": None,
        "salary_max": None,
        "salary_currency": None,
        "salary_text": None,  # Intentionally omitted to verify graceful handling
        "employment_type": "Full-time",
        "application_url": "https://example.com/careers/junior-python-engineer",
    },
    {
        "external_id": "demo-005",
        "title": "DevOps & Cloud Platform Engineer",
        "company": "Stratos Infrastructure (Sample)",
        "description": (
            "Automate container orchestration, CI/CD pipelines, and observability stacks across AWS and Kubernetes. "
            "Implement security best practices, Terraform modules, and zero-downtime deployments."
        ),
        "required_skills": ["Docker", "Kubernetes", "AWS", "Terraform", "CI/CD", "Linux"],
        "preferred_skills": ["Python", "Prometheus", "Nginx", "Application Security"],
        "min_experience_years": 4.0,
        "experience_text": "4+ years managing production cloud infrastructure",
        "education_requirement": "Bachelor's degree in Computer Science or equivalent",
        "location": "Seattle, WA",
        "work_mode": "remote",
        "salary_min": 140000,
        "salary_max": 175000,
        "salary_currency": "USD",
        "salary_text": "$140,000 - $175,000 / year",
        "employment_type": "Full-time",
        "application_url": "https://example.com/careers/devops-cloud-engineer",
    },
    {
        "external_id": "demo-006",
        "title": "Data Scientist - People Analytics",
        "company": "Beacon Workforce Insights (Sample)",
        "description": (
            "Analyze hiring funnel metrics, build ethical and explainable candidate matching analytics, "
            "and deliver interactive visualizations to leadership."
        ),
        "required_skills": ["Python", "Pandas", "SQL", "Statistics", "Data Analysis", "Data Visualization"],
        "preferred_skills": ["Scikit-learn", "Natural Language Processing", "Communication"],
        "min_experience_years": 2.0,
        "experience_text": "2+ years in data science or analytics",
        "education_requirement": "Bachelor's or Master's in Data Science, Statistics, or Economics",
        "location": "Chicago, IL",
        "work_mode": "hybrid",
        "salary_min": 110000,
        "salary_max": 135000,
        "salary_currency": "USD",
        "salary_text": "$110,000 - $135,000 / year",
        "employment_type": "Full-time",
        "application_url": "https://example.com/careers/data-scientist-analytics",
    },
    {
        "external_id": "demo-007",
        "title": "Application Security Engineer",
        "company": "Aegis Cyber Defense (Sample)",
        "description": (
            "Lead secure architecture reviews, OAuth2/JWT hardening, static/dynamic analysis, and vulnerability triage "
            "for cloud-native Python and TypeScript applications."
        ),
        "required_skills": ["Application Security", "Authentication & Authorization", "Python", "Cryptography"],
        "preferred_skills": ["Penetration Testing", "Docker", "AWS", "CI/CD"],
        "min_experience_years": 3.0,
        "experience_text": "3+ years in AppSec or product security",
        "education_requirement": "Bachelor's degree in Cybersecurity or Computer Science",
        "location": "Boston, MA",
        "work_mode": "remote",
        "salary_min": 145000,
        "salary_max": 180000,
        "salary_currency": "USD",
        "salary_text": "$145,000 - $180,000 / year",
        "employment_type": "Full-time",
        "application_url": "https://example.com/careers/appsec-engineer",
    },
    {
        "external_id": "demo-008",
        "title": "AI Product Engineer (LLM & Document Intelligence)",
        "company": "LexiFlow AI (Sample)",
        "description": (
            "Ship production document extraction and OCR workflows with PyMuPDF, Tesseract, FastAPI, and React. "
            "Focus on grounded extraction without hallucinations and fast CPU inference."
        ),
        "required_skills": ["Python", "FastAPI", "React", "Computer Vision", "Large Language Models", "Natural Language Processing"],
        "preferred_skills": ["TypeScript", "PostgreSQL", "Pytest", "Sentence Transformers"],
        "min_experience_years": 2.0,
        "experience_text": "2+ years shipping AI-powered web products",
        "education_requirement": None,
        "location": "Remote",
        "work_mode": "remote",
        "salary_min": 130000,
        "salary_max": 165000,
        "salary_currency": "USD",
        "salary_text": "$130,000 - $165,000 / year",
        "employment_type": "Full-time",
        "application_url": "https://example.com/careers/ai-product-engineer",
    },
]


def _make_dedup_hash(company: str, title: str, location: str) -> str:
    norm = f"{company.strip().lower()}|{title.strip().lower()}|{location.strip().lower()}"
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()


def seed_database(db: Session) -> None:
    """Populate baseline skills, demo users, demo job sources, and sample listings idempotently."""
    # 1. Seed SkillDictionary
    seen_skills: set[str] = set()
    for canonical, category, synonyms in SKILL_SEED_DATA:
        if canonical in seen_skills:
            continue
        seen_skills.add(canonical)
        existing = db.query(SkillDictionary).filter(SkillDictionary.canonical_name == canonical).first()
        if not existing:
            db.add(
                SkillDictionary(
                    canonical_name=canonical,
                    category=category,
                    synonyms_json=synonyms,
                    is_active=True,
                )
            )
    db.flush()

    # 2. Seed Demo Users (Admin, Recruiter, Job Seeker)
    demo_users = [
        ("admin@careermatch.dev", "Admin123!", "Alex Mercer (Admin)", "admin"),
        ("recruiter@careermatch.dev", "Recruiter123!", "Jordan Rivera", "recruiter"),
        ("seeker@careermatch.dev", "Seeker123!", "Priya Nair", "job_seeker"),
    ]
    user_map: dict[str, User] = {}
    for email, raw_pw, full_name, role in demo_users:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            user = User(
                email=email,
                hashed_password=hash_password(raw_pw),
                full_name=full_name,
                role=role,
                is_active=True,
            )
            db.add(user)
            db.flush()
            if role == "recruiter":
                db.add(
                    RecruiterProfile(
                        user_id=user.id,
                        company_name="CareerMatch Talent Partners",
                        department="Engineering Recruiting",
                        title="Senior Technical Recruiter",
                    )
                )
            elif role == "job_seeker":
                db.add(
                    CandidateProfile(
                        user_id=user.id,
                        full_name=full_name,
                        email=email,
                        location="San Francisco, CA",
                        preferred_work_mode="remote",
                        headline="Full-Stack Python & React Engineer",
                    )
                )
            db.add(
                NotificationPreference(
                    user_id=user.id,
                    alerts_enabled=True,
                    email_enabled=False,
                    frequency="daily",
                    min_match_score=60.0,
                    reminders_enabled=True,
                    unsubscribe_token=secrets.token_urlsafe(24),
                )
            )
        user_map[role] = user
    db.flush()

    # 3. Seed JobSources
    sources_spec = [
        ("Demo Sample Jobs", "demo", "internal://sample-jobs", True, True, {"label": "Clearly labeled sample listings for demonstration"}),
        ("Remotive Public API", "remotive", "https://remotive.com/api/remote-jobs", True, False, {"category": "software-dev", "limit": 25}),
        ("Arbeitnow Public API", "arbeitnow", "https://www.arbeitnow.com/api/job-board-api", True, False, {"limit": 25}),
        ("Adzuna Jobs API", "adzuna", "https://api.adzuna.com/v1/api/jobs", False, False, {"country": "us", "requires_credentials": ["ADZUNA_APP_ID", "ADZUNA_APP_KEY"]}),
        ("Greenhouse Job Boards", "greenhouse", "https://boards-api.greenhouse.io/v1/boards", False, False, {"board_tokens": []}),
        ("Lever Job Boards", "lever", "https://api.lever.co/v0/postings", False, False, {"companies": []}),
    ]
    demo_source = None
    for name, ptype, base_url, enabled, is_demo, cfg in sources_spec:
        src = db.query(JobSource).filter(JobSource.name == name).first()
        if not src:
            src = JobSource(
                name=name,
                provider_type=ptype,
                base_url=base_url,
                is_enabled=enabled,
                is_demo=is_demo,
                config_json=cfg,
                last_status="ready",
            )
            db.add(src)
            db.flush()
        if ptype == "demo":
            demo_source = src

    # 4. Seed Sample JobListings from Demo Provider
    now = datetime.now(timezone.utc)
    if demo_source:
        for idx, item in enumerate(DEMO_JOBS):
            d_hash = _make_dedup_hash(item["company"], item["title"], item["location"])
            exists = db.query(JobListing).filter(JobListing.dedup_hash == d_hash).first()
            if not exists:
                db.add(
                    JobListing(
                        source_id=demo_source.id,
                        external_id=item["external_id"],
                        dedup_hash=d_hash,
                        title=item["title"],
                        company=item["company"],
                        description=item["description"],
                        required_skills_json=item["required_skills"],
                        preferred_skills_json=item["preferred_skills"],
                        min_experience_years=item["min_experience_years"],
                        experience_text=item["experience_text"],
                        education_requirement=item["education_requirement"],
                        location=item["location"],
                        work_mode=item["work_mode"],
                        salary_min=item["salary_min"],
                        salary_max=item["salary_max"],
                        salary_currency=item["salary_currency"],
                        salary_text=item["salary_text"],
                        employment_type=item["employment_type"],
                        posted_at=now - timedelta(days=idx + 1),
                        expires_at=now + timedelta(days=30),
                        application_url=item["application_url"],
                        source_name=demo_source.name,
                        is_sample=True,
                        is_expired=False,
                        last_verified_at=now,
                    )
                )
        demo_source.last_synced_at = now
        demo_source.last_status = f"Seeded {len(DEMO_JOBS)} sample listings"

    # 5. Seed Sample Recruiter JobDescriptions
    recruiter = user_map.get("recruiter")
    if recruiter:
        existing_jd_count = db.query(JobDescription).filter(JobDescription.recruiter_id == recruiter.id).count()
        if existing_jd_count == 0:
            db.add_all(
                [
                    JobDescription(
                        recruiter_id=recruiter.id,
                        title="Senior Backend & NLP Engineer",
                        company_name="CareerMatch Talent Partners",
                        description=(
                            "We are seeking an experienced Python & NLP engineer to architect document parsing pipelines, "
                            "FastAPI microservices, PostgreSQL data models, and semantic candidate matching engines."
                        ),
                        required_skills_json=["Python", "FastAPI", "PostgreSQL", "Natural Language Processing", "Scikit-learn"],
                        preferred_skills_json=["spaCy", "Sentence Transformers", "Docker", "Pytest"],
                        min_experience_years=3.0,
                        education_requirement="Bachelor's in Computer Science",
                        location="San Francisco, CA",
                        work_mode="hybrid",
                        salary_min=140000,
                        salary_max=175000,
                        salary_currency="USD",
                        status="open",
                    ),
                    JobDescription(
                        recruiter_id=recruiter.id,
                        title="Full-Stack React & Python Engineer",
                        company_name="CareerMatch Talent Partners",
                        description=(
                            "Build interactive analytics dashboards in React and TypeScript backed by FastAPI and SQLAlchemy."
                        ),
                        required_skills_json=["React", "TypeScript", "Python", "FastAPI", "SQL"],
                        preferred_skills_json=["Tailwind CSS", "PostgreSQL", "Docker", "Git"],
                        min_experience_years=2.0,
                        education_requirement="Bachelor's degree in Software Engineering or equivalent",
                        location="Remote",
                        work_mode="remote",
                        salary_min=120000,
                        salary_max=150000,
                        salary_currency="USD",
                        status="open",
                    ),
                ]
            )

    db.commit()
