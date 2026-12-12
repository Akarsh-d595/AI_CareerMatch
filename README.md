# AI CareerMatch – Intelligent Resume Parser, Candidate Screening & Job Recommendation System

AI CareerMatch is a production-oriented full-stack web application built with **React + TypeScript + Vite + Tailwind CSS** on the frontend and **FastAPI + SQLAlchemy + Alembic + spaCy + Scikit-learn + Sentence Transformers** on the backend.

It supports **Recruiters / Admins** (bulk resume parsing, weighted candidate screening, side-by-side comparison, hiring pipeline management, CSV/Excel/PDF exports, dynamic skill dictionary, and automation admin) and **Job Seekers** (resume analysis, skill verification, personalized job recommendations, saved jobs with reminders, 7-stage application tracker, and configurable alerts).

---

## Key Features & Ethical Guardrails

- **Multi-Format Resume Extraction**: Digital PDF (`PyMuPDF`), DOCX (`python-docx`), PNG/JPG/JPEG and scanned PDFs (`Tesseract OCR` + `Pillow`), with magic-byte, extension, size, empty, and corrupted file checks.
- **Regex & NLP Pipeline**: Deterministic extraction of emails, phones, LinkedIn/GitHub/portfolio URLs, date ranges, and evidence-backed years of experience; section detection (Summary, Technical Skills, Soft Skills, Work Experience, Education, Projects, Certifications, Achievements); spaCy NER & EntityRuler; NLTK stemming/stop-word processing. Uncertain fields are flagged explicitly—missing data is never invented.
- **Dynamic Skill Dictionary**: Covers 13 skill categories with synonym resolution (e.g., `JS -> JavaScript`, `ReactJS -> React`, `ML -> Machine Learning`, `NLP -> Natural Language Processing`, `Postgres -> PostgreSQL`), editable via the Settings UI or REST API without modifying source code.
- **Transparent & Fair Scoring**:
  - Recruiter Matching defaults: Required Skills (40%), Preferred Skills (20%), Semantic Similarity (15%), Experience (15%), Education (10%).
  - Job Seeker Recommendations defaults: Required Skills (40%), Semantic Similarity (25%), Experience (15%), Preferred Skills (10%), Education (5%), Location/Work-Mode (5%).
  - Uses `all-MiniLM-L6-v2` Sentence Transformers (CPU-cached singleton) with automatic TF-IDF cosine similarity fallback on low-resource/offline systems.
  - Compatibility scores are **not** presented as hiring probabilities, no protected characteristics are used, and candidates are never auto-rejected.
- **Automated Job Discovery & Notifications**: Pluggable provider adapters (`DemoJobProvider` with clearly labeled sample jobs, `RemotiveJobProvider`, `AdzunaJobProvider`, `GreenhouseJobProvider`), cross-source deduplication, APScheduler background jobs, and SMTP / Resend / Console email dispatch with unsubscribe controls.

---

## Project Structure

```text
ai-careermatch/
├── .env.example
├── docker-compose.yml
├── README.md
├── backend/
│   ├── alembic/
│   ├── alembic.ini
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── sample_data/
│   ├── tests/
│   └── app/
│       ├── main.py
│       ├── core/
│       ├── db/
│       ├── schemas/
│       ├── services/
│       └── api/routers/
└── frontend/
    ├── Dockerfile
    ├── package.json
    ├── vite.config.ts
    └── src/
```

---

## Local Setup & Run Commands (Windows PowerShell)

### 1. Copy Environment File
```powershell
cd C:\Users\akars\.gemini\antigravity\scratch\ai-careermatch
Copy-Item .env.example .env
```

### 2. Backend Setup & Migration (PowerShell)
```powershell
cd C:\Users\akars\.gemini\antigravity\scratch\ai-careermatch\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
python sample_data\generate_samples.py
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 3. Frontend Setup & Dev Server (New PowerShell Window)
```powershell
cd C:\Users\akars\.gemini\antigravity\scratch\ai-careermatch\frontend
npm install
npm run dev
```
If `node` is installed in `C:\Tools\node-v22.14.0-win-x64` rather than global PATH:
```powershell
$env:PATH = "C:\Tools\node-v22.14.0-win-x64;" + $env:PATH
npm.cmd install
npm.cmd run dev
```

---

## Local Setup & Run Commands (Windows Command Prompt / CMD)

### 1. Copy Environment File & Start Backend (CMD)
```cmd
cd C:\Users\akars\.gemini\antigravity\scratch\ai-careermatch
copy .env.example .env
cd backend
python -m venv .venv
.\.venv\Scripts\activate.bat
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
python sample_data\generate_samples.py
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 2. Start Frontend (New CMD Window)
```cmd
cd C:\Users\akars\.gemini\antigravity\scratch\ai-careermatch\frontend
set PATH=C:\Tools\node-v22.14.0-win-x64;%PATH%
npm install
npm run dev
```

---

## Running Automated Tests

```powershell
cd C:\Users\akars\.gemini\antigravity\scratch\ai-careermatch\backend
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Default Seeded Demo Accounts

| Role | Email | Password |
| :--- | :--- | :--- |
| **Admin** | `admin@careermatch.dev` | `Admin123!` |
| **Recruiter** | `recruiter@careermatch.dev` | `Recruiter123!` |
| **Job Seeker** | `seeker@careermatch.dev` | `Seeker123!` |

---

## External Credentials & Optional System Dependencies

1. **PostgreSQL** (optional for local dev; defaults to SQLite `ai_careermatch.db`):
   Set `DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5432/ai_careermatch` in `.env`.
2. **Tesseract OCR** (required only for live scanned PDFs / PNG / JPG image OCR):
   Install Tesseract OCR on Windows and set `TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe` in `.env`.
3. **Adzuna Jobs API** (optional live job provider):
   Set `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` in `.env` and enable the Adzuna source in Admin Settings.
4. **Greenhouse Job Boards** (optional live employer boards):
   Set `GREENHOUSE_BOARD_TOKENS=stripe,airbnb` (comma-separated permitted public board tokens) in `.env`.
5. **Email Delivery** (defaults to `EMAIL_PROVIDER=console`):
   - **Resend**: set `EMAIL_PROVIDER=resend` and `RESEND_API_KEY=...`
   - **SMTP**: set `EMAIL_PROVIDER=smtp`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`.

---

## API Documentation

Once the backend is running, interactive API documentation is available at:
- Swagger UI: `http://127.0.0.1:8000/api/docs`
- ReDoc: `http://127.0.0.1:8000/api/redoc`
- Health Check: `http://127.0.0.1:8000/api/health`

Frontend runs at `http://localhost:5173` and proxies `/api/*` requests to `http://127.0.0.1:8000`.

---

## Docker Deployment

```powershell
Copy-Item .env.example .env
docker compose up --build -d
```
- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000/api/docs`
- PostgreSQL: `localhost:5432`
