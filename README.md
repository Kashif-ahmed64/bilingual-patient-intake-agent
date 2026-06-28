# Bilingual Patient Intake Agent

Secure, production-grade **Urdu/English** medical intake pipeline. Upload patient audio, receive a PII-redacted transcript and structured English clinical report — powered by Deepgram Nova-2 and Groq Llama 3.3.

## Architecture

```
Frontend (Next.js) ──HTTPS──▶ FastAPI Gateway
                                  │
                    ┌─────────────┼─────────────┐
                    ▼             ▼             ▼
              PII Sanitizer   Deepgram      Groq + Instructor
                    │             │             │
                    └─────────────┴─────────────┘
                                  │
                                  ▼
                         PostgreSQL (Supabase)
                         TLS 1.3 + RLS enabled
```

## Security Features

| Guardrail | Implementation |
|-----------|----------------|
| Zero Data Retention | Deepgram `mip_opt_out=True`, empty `tag=[]` |
| PII Obfuscation | Regex redaction for CNIC, phone, email before external calls |
| Database SSL | `ssl.TLSVersion.TLSv1_3` enforced via asyncpg |
| Row Level Security | RLS policies on `patient_intakes` table |
| Secrets | All keys via `.env` — nothing hardcoded |
| Error masking | Global FastAPI handlers hide stack traces |

## Prerequisites

- Python 3.11+
- Node.js 18+
- Free accounts: [Deepgram](https://console.deepgram.com), [Groq Cloud](https://console.groq.com), [Supabase](https://supabase.com) (optional for persistence)

## Phase 1 — Environment Setup

### 1. Backend virtual environment

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure secrets

```bash
cp .env.example .env
```

Edit `.env` with your API keys:

```env
DEEPGRAM_API_KEY=dg_xxxxxxxx
GROQ_API_KEY=gsk_xxxxxxxx
DATABASE_URL=postgresql://postgres:...@db.xxxxx.supabase.co:5432/postgres?sslmode=require
CORS_ORIGINS=http://localhost:3000
```

> **Note:** `DATABASE_URL` is optional for local dev. Without it, the API processes intakes in-memory and skips persistence.

### 3. Frontend environment

```bash
cd ../frontend
cp .env.local.example .env.local
npm install
```

## Phase 2 & 3 — Run Locally

**Terminal 1 — Backend:**

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 — Frontend:**

```bash
cd frontend
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) and upload a `.wav` / `.mp3` intake recording.

API docs (dev only): [http://localhost:8000/docs](http://localhost:8000/docs)

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Service health check |
| `POST` | `/api/intake/process` | Upload audio → transcript + clinical JSON |
| `GET` | `/api/intake/{id}` | Retrieve a persisted intake record |

### Example cURL

```bash
curl -X POST http://localhost:8000/api/intake/process \
  -F "audio=@sample_intake.wav"
```

## Directory Layout

```
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI gateway + exception handlers
│   │   ├── security.py          # PII regex sanitization
│   │   ├── schemas.py           # Pydantic v2 models
│   │   ├── config.py            # Environment settings
│   │   ├── database.py          # PostgreSQL + TLS 1.3 + RLS
│   │   └── services/
│   │       ├── transcription.py # Deepgram Nova-2
│   │       └── extraction.py    # Groq + Instructor
│   ├── migrations/
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── app/                     # Next.js 14 App Router
│   ├── components/
│   │   └── AudioUploader.tsx    # Drag-and-drop with file validation
│   └── package.json
└── README.md
```

## Database Migration (Supabase)

Run `backend/migrations/001_patient_intakes.sql` in the Supabase SQL Editor, or let the backend auto-create the schema on first connection.

## Deployment (Phase 5 Preview)

| Component | Platform | Env Vars |
|-----------|----------|----------|
| Backend | Render / Railway | All `backend/.env` keys |
| Frontend | Vercel | `NEXT_PUBLIC_API_URL=https://your-api.onrender.com` |
| Database | Supabase | Enable SSL, disable public port |

Set `ENVIRONMENT=production` on the backend to disable `/docs`.

## License

MIT — for portfolio and educational use. Not intended as a certified medical device.
