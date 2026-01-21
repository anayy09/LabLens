# LabLens 🔬

A personal lab report vault, trend dashboard, and visit brief generator. Upload lab reports, track biomarkers over time, and generate AI-powered summaries with questions to ask your clinician.

> ⚠️ **Medical Disclaimer**: LabLens is for educational and informational purposes only. It does not provide medical advice, diagnosis, or treatment recommendations. Always consult with a qualified healthcare provider for interpretation of your lab results and medical decisions.

---

## Features

- 📤 **Upload Reports** - Drag-and-drop upload for JSON, CSV, PDF, and images
- 📊 **Timeline Dashboard** - Interactive charts tracking lab markers over time
- 🔍 **Marker Search** - Quick search across 25+ common biomarkers
- 📈 **Compare Reports** - Side-by-side diff view highlighting changes
- 🤖 **AI Copilot** - Plain-English explanations and questions for your doctor
- 📋 **Visit Brief** - Export a summary for your next appointment
- 🌙 **Dark Mode** - Light/dark theme toggle
- ⌨️ **Keyboard Navigation** - Command palette (Ctrl+K) for quick access

---

## Screenshots

```
┌─────────────────────────────────────────────────────────────┐
│ LabLens Dashboard                                           │
├─────────────────────────────────────────────────────────────┤
│ ┌───────────┐ ┌───────────┐ ┌───────────┐                   │
│ │ Total     │ │ Out of    │ │ Latest    │                   │
│ │ Markers   │ │ Range     │ │ Upload    │                   │
│ │    15     │ │    3      │ │ Jan 15... │                   │
│ └───────────┘ └───────────┘ └───────────┘                   │
│                                                             │
│ Notable Changes                                             │
│ ├─ LDL Cholesterol  ↑ +12.5%   105 → 118 mg/dL             │
│ ├─ Hemoglobin A1c   ↓ -5.2%    5.8 → 5.5 %                 │
│ └─ TSH              — 0%       2.1 → 2.1 mIU/L             │
└─────────────────────────────────────────────────────────────┘
```

---

## Quick Start

### Prerequisites

- [Docker](https://www.docker.com/get-started) (Docker Desktop or Docker Engine)
- [Docker Compose](https://docs.docker.com/compose/) (included with Docker Desktop)

### 1. Clone & Setup

```bash
git clone <your-repo-url> lablens
cd lablens
cp .env.template .env
```

### 2. Configure Environment (Optional)

Edit `.env` to customize settings:

```bash
# Database
POSTGRES_USER=lablens
POSTGRES_PASSWORD=your_secure_password
POSTGRES_DB=lablens

# JWT Secret (generate with: openssl rand -hex 32)
JWT_SECRET=your_jwt_secret_here

# AI Integration (optional - uses mock if not set)
AI_API_KEY=your_api_key
AI_BASE_URL=https://api.ai.it.ufl.edu
AI_MODEL=gpt-oss-120b
```

### 3. Start Services

```bash
docker-compose up --build
```

This starts:
- **PostgreSQL** (localhost:5432)
- **Redis** (localhost:6379)
- **MinIO** (localhost:9000, console: 9001)
- **API** (localhost:8000)
- **Web** (localhost:3000)

### 4. Seed Demo Data

```bash
docker-compose exec api python -m app.seed
```

This creates:
- Demo user: `demo@lablens.local` / `demo123`
- 2 sample reports with 60+ lab results

### 5. Access the App

Open [http://localhost:3000](http://localhost:3000) and log in with demo credentials.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                           Client                                │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │           Next.js (React + TypeScript)                    │  │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────────────┐ │  │
│  │  │ Tailwind│ │ shadcn  │ │ Framer  │ │ Recharts        │ │  │
│  │  │ CSS     │ │ /ui     │ │ Motion  │ │ (Charts)        │ │  │
│  │  └─────────┘ └─────────┘ └─────────┘ └─────────────────┘ │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              │                                  │
└──────────────────────────────┼──────────────────────────────────┘
                               │ REST API
┌──────────────────────────────┼──────────────────────────────────┐
│                              ▼                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                FastAPI (Python 3.11)                      │  │
│  │  ┌─────────────┐ ┌─────────────┐ ┌────────────────────┐  │  │
│  │  │ Auth        │ │ Extraction  │ │ AI Service         │  │  │
│  │  │ (JWT)       │ │ Worker      │ │ (Mock/GPT)         │  │  │
│  │  └─────────────┘ └─────────────┘ └────────────────────┘  │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              │                                  │
│         ┌────────────────────┼────────────────────┐            │
│         ▼                    ▼                    ▼            │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐     │
│  │  PostgreSQL  │    │    Redis     │    │    MinIO     │     │
│  │  (Data)      │    │  (Job Queue) │    │  (Files)     │     │
│  └──────────────┘    └──────────────┘    └──────────────┘     │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
                              Backend
```

---

## Project Structure

```
lablens/
├── apps/
│   ├── api/                    # FastAPI backend
│   │   ├── alembic/            # Database migrations
│   │   ├── app/
│   │   │   ├── routes/         # API endpoints
│   │   │   ├── models.py       # SQLAlchemy models
│   │   │   ├── schemas.py      # Pydantic schemas
│   │   │   ├── auth.py         # JWT authentication
│   │   │   ├── ai_service.py   # AI integration
│   │   │   ├── extraction.py   # Report parsing
│   │   │   ├── normalizer.py   # Marker normalization
│   │   │   └── seed.py         # Demo data seeder
│   │   ├── tests/              # Unit tests
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   │
│   └── web/                    # Next.js frontend
│       ├── src/
│       │   ├── app/            # App Router pages
│       │   ├── components/     # React components
│       │   └── lib/            # Utilities & API client
│       ├── Dockerfile
│       └── package.json
│
├── packages/
│   └── shared/
│       └── marker_dictionary.json  # 25+ biomarker definitions
│
├── infra/
│   └── docker-compose.yml
│
├── .env.template
└── README.md
```

---

## Data Model

```
┌──────────────┐       ┌──────────────┐       ┌──────────────────┐
│    User      │       │    Report    │       │   LabResult      │
├──────────────┤       ├──────────────┤       ├──────────────────┤
│ id           │1─────*│ id           │1─────*│ id               │
│ email        │       │ user_id (FK) │       │ report_id (FK)   │
│ password     │       │ filename     │       │ marker_id        │
│ full_name    │       │ status       │       │ marker_display   │
│ unit_pref    │       │ source_type  │       │ value            │
│ theme_pref   │       │ uploaded_at  │       │ units            │
│ created_at   │       │ processed_at │       │ ref_low          │
└──────────────┘       └──────────────┘       │ ref_high         │
                                              │ collected_date   │
                                              │ is_approved      │
                                              └──────────────────┘
```

---

## API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/login` | Login with email/password |
| POST | `/auth/register` | Create new account |
| GET | `/auth/me` | Get current user profile |

### Reports
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/reports/upload` | Upload a lab report |
| GET | `/reports` | List all reports |
| GET | `/reports/{id}` | Get report details |
| GET | `/reports/{id}/results` | Get extracted results |
| POST | `/reports/{id}/approve` | Approve and commit results |

### Results
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/results` | List results (with filters) |
| PATCH | `/results/{id}` | Update a result |

### Markers
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/markers` | List all markers |
| GET | `/markers/search` | Search markers by name |
| GET | `/markers/{id}/timeline` | Get marker history |

### AI
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/ai/explain-marker` | Get marker explanation |
| POST | `/ai/visit-brief` | Generate visit summary |

### Dashboard
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/dashboard/summary` | Get dashboard stats |

---

## Demo Data Format

### JSON Upload

```json
{
  "collected_date": "2024-01-15",
  "results": [
    {
      "name": "Hemoglobin",
      "value": 14.2,
      "units": "g/dL",
      "ref_low": 12.0,
      "ref_high": 17.5
    },
    {
      "name": "LDL Cholesterol",
      "value": 118,
      "units": "mg/dL",
      "ref_low": 0,
      "ref_high": 100
    }
  ]
}
```

### CSV Upload

```csv
name,value,units,ref_low,ref_high,collected_date
Hemoglobin,14.2,g/dL,12.0,17.5,2024-01-15
LDL Cholesterol,118,mg/dL,0,100,2024-01-15
```

---

## Supported Markers (25+)

| Category | Markers |
|----------|---------|
| **Complete Blood Count** | Hemoglobin, Hematocrit, RBC, WBC, Platelets, MCV, MCH, MCHC |
| **Lipid Panel** | Total Cholesterol, LDL, HDL, Triglycerides |
| **Metabolic** | Glucose, HbA1c, Creatinine, BUN, eGFR |
| **Liver** | ALT, AST, Alkaline Phosphatase, Bilirubin |
| **Thyroid** | TSH, Free T4, Free T3 |
| **Vitamins** | Vitamin D, Vitamin B12, Folate |
| **Other** | Iron, Ferritin, CRP |

---

## AI Safety

LabLens AI is configured with strict safety guardrails:

- ❌ No diagnoses or disease identification
- ❌ No treatment or medication recommendations
- ❌ No urgency language ("you must", "immediately")
- ✅ General educational explanations only
- ✅ Always includes "consult your healthcare provider"
- ✅ Disclaimer on every response

If the `AI_API_KEY` environment variable is not set, the system uses a deterministic mock provider that returns pre-written safe responses.

---

## Development

### Run API Locally

```bash
cd apps/api
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows
pip install -r requirements.txt

# Set environment variables
export DATABASE_URL=postgresql://lablens:lablens@localhost:5432/lablens
export REDIS_URL=redis://localhost:6379/0
export MINIO_ENDPOINT=localhost:9000

# Run migrations
alembic upgrade head

# Start server
uvicorn app.main:app --reload
```

### Run Frontend Locally

```bash
cd apps/web
npm install
npm run dev
```

### Run Tests

```bash
cd apps/api
pytest tests/
```

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `POSTGRES_USER` | lablens | Database username |
| `POSTGRES_PASSWORD` | lablens | Database password |
| `POSTGRES_DB` | lablens | Database name |
| `DATABASE_URL` | (constructed) | Full connection string |
| `REDIS_URL` | redis://redis:6379/0 | Redis connection |
| `MINIO_ENDPOINT` | minio:9000 | MinIO endpoint |
| `MINIO_ACCESS_KEY` | minioadmin | MinIO access key |
| `MINIO_SECRET_KEY` | minioadmin | MinIO secret key |
| `JWT_SECRET` | (required) | Secret for JWT tokens |
| `AI_API_KEY` | (optional) | API key for AI service |
| `AI_BASE_URL` | https://api.ai.it.ufl.edu | AI service base URL |
| `AI_MODEL` | gpt-oss-120b | AI model to use |

---

## License

MIT License - See [LICENSE](LICENSE) for details.

---

## Disclaimer

This software is provided for educational purposes only. It is not intended to be a substitute for professional medical advice, diagnosis, or treatment. Always seek the advice of your physician or other qualified health provider with any questions you may have regarding a medical condition. Never disregard professional medical advice or delay in seeking it because of something you have read or seen in this application.
