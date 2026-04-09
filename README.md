# TiMemo — The Secretary Friend

A personality-adaptive cognitive assistant that uses Big Five personality data to deliver personalized productivity interventions through a conversational interface.

## Project Structure

```
timemo/
├── supabase/
│   └── migration.sql        # Database tables + RLS policies
├── backend/
│   ├── main.py              # FastAPI application
│   ├── agents.py            # Orchestrator + Productivity Agent
│   ├── assessment.py        # BFI-10 scoring logic
│   ├── profile_configs.py   # Modular profile + intervention configs
│   ├── requirements.txt     # Python dependencies
│   └── .env.example         # Environment variable template
└── frontend/
    ├── src/
    │   ├── App.jsx           # Main app with screen routing
    │   ├── App.css           # All styles
    │   ├── main.jsx          # Entry point
    │   ├── pages/
    │   │   ├── LoginPage.jsx
    │   │   ├── AssessmentPage.jsx
    │   │   ├── ProfileRevealPage.jsx
    │   │   └── ChatPage.jsx
    │   └── utils/
    │       └── api.js        # API client
    ├── index.html
    ├── package.json
    ├── vite.config.js
    └── .env
```

## Setup Instructions

### 1. Supabase

1. Create a new project at [supabase.com](https://supabase.com)
2. Go to the SQL Editor and run the contents of `supabase/migration.sql`
3. Go to Settings > API and note down:
   - Project URL (e.g. `https://abc123.supabase.co`)
   - `anon` public key
   - `service_role` secret key
4. Go to Authentication > Settings and:
   - Make sure email auth is enabled
   - Disable email confirmation for development (Settings > Auth > Email > toggle off "Confirm email")

### 2. Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env  # On Windows: copy .env.example .env
# Edit .env with your Supabase and Gemini credentials

# Run the server
uvicorn main:app --reload --port 8000
```

The backend will be available at `http://localhost:8000`.

> **Windows note:** Port 8000 can be blocked on Windows (e.g. by Hyper-V). If you get a socket permissions error, use a different port:
> ```cmd
> venv\Scripts\python.exe -m uvicorn main:app --reload --port 8080
> ```
> Then update `frontend/.env` to match: `VITE_API_URL=http://localhost:8080`

### 3. Frontend

```bash
cd frontend

# Install dependencies
npm install

# Create .env file
echo "VITE_API_URL=http://localhost:8000" > .env
# Adjust the URL if you changed the backend port

# Run dev server
npm run dev
```

The frontend will be available at `http://localhost:3000`.

## Environment Variables

### Backend (.env)

| Variable | Description |
|----------|-------------|
| `SUPABASE_URL` | Your Supabase project URL |
| `SUPABASE_KEY` | Supabase `anon` public key |
| `SUPABASE_SERVICE_KEY` | Supabase `service_role` key |
| `GEMINI_API_KEY` | Google Gemini API key (get one at [aistudio.google.com](https://aistudio.google.com)) |

### Frontend (.env)

| Variable | Description |
|----------|-------------|
| `VITE_API_URL` | Backend URL (default: `http://localhost:8000`) |

## What Session 1 Delivers

- User signup/login with Supabase Auth
- BFI-10 personality assessment with scoring
- Profile assignment (Perfectionist, Dreamer, Reliable)
- Profile reveal screen with Big Five visualization
- Chat interface with personality-matched responses
- Task atomizing intervention for Perfectionist profiles
- Message persistence in Supabase
- Feedback (thumbs up/down) on assistant messages
- Sidebar showing profile, current task, and core goals

## Architecture

- **Tier 4 Multi-Agent**: Orchestrator + 3 Specialists (Productivity active in Session 1)
- **Control Strategy**: Scripted execution
- **LLM Pattern**: Two-call (structured cognitive work → persona voice rendering)
- **Database**: Supabase (PostgreSQL with RLS, no vector DB)
- **Memory Model**: Working memory (today's messages) + Long-term (user_memories) + Compressed (daily_summaries, Session 2)
