# LegalGPT

A plain-language guide to Indian law, in English and Hindi. Describe what happened and it returns the
applicable sections, what to expect, what to do next and the right helplines. It covers criminal law
under the BNS, BNSS and BSA (which replaced the IPC, CrPC and Evidence Act on 1 July 2024) and
employment law under the four Labour Codes. A separate tab searches scholarships.

Live: https://legal-gpt-opal.vercel.app/local-law
API health: https://legalgpt-api-6609.onrender.com/health (the free instance sleeps when idle and can take about a minute to wake)

This is general information, not legal advice.

## How an answer is made

1. A keyword router (English and Devanagari) picks one of 17 categories. If no rule matches, a small
   embedding model (all-MiniLM-L6-v2 via fastembed, ONNX, CPU) searches the knowledge base.
2. The best record from `backend/data/kb.json` is returned. It holds 253 reviewed situations in 38 answer
   groups. Sections, penalties and helplines come only from these records.
3. Optionally, a free-tier LLM (Groq, Gemini or OpenRouter) rewrites the matched record for the user's
   situation, in Hindi or English. The output is rejected unless it is valid JSON, fits the situation,
   contains no number that is absent from the record, and never mentions the IPC or CrPC. On any failure
   the reviewed text is returned unchanged, with a `fallback_reason`.
4. Hindi queries are first restated in English by the same LLM for routing, because the embedding model
   is English-only. Without a key, Devanagari keyword rules take over and the answer is marked as the
   closest match.

## Repository layout

    backend/            FastAPI service
      app/services/     law_engine, legal_router, hindi_terms, llm_service, scholarship_service
      data/             kb.json + kb_embeddings.npy (generated), legal_dataset.jsonl (generator output)
      scripts/          generate_legal_data.py -> build_kb.py -> eval_semantic.py
      tests/            pytest (the LLM is stubbed; no network or key needed)
      SOURCES.md        what was checked against a source and what still needs a spot-check
    frontend/           React app (Create React App), deployed on Vercel
    render.yaml         Render blueprint for the free backend

## Run locally

    cd backend
    python3 -m venv .venv && . .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env              # set JWT_SECRET; LLM_* are optional
    python3 scripts/prefetch_model.py
    uvicorn app.main:app --reload

    cd frontend
    cp .env.example .env.local        # REACT_APP_BACKEND_URL=http://localhost:8000
    npm install
    npm start

Open http://localhost:3000/local-law. Add `?preview=1` for the embeddable preview mode, `?lang=hi` for Hindi.

## Environment variables

| Where | Name | Purpose |
|---|---|---|
| Backend | `JWT_SECRET` | Required. Signs auth tokens. |
| Backend | `CORS_ORIGINS`, `DATABASE_URL`, `SEMANTIC` | Origins, SQLite path, `0` for keyword-only mode on tiny instances. |
| Backend | `LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY` | Optional LLM layer. With no key the app runs on the reviewed templates. |
| Backend | `LLM_TIMEOUT_S`, `LLM_DAILY_CAP`, `LLM_PER_IP_PER_MIN`, `LLM_CACHE_SIZE` | Quota protection for free tiers. |
| Frontend | `REACT_APP_BACKEND_URL` | API base URL. |

## Tests

    cd backend && python3 -m pytest -q tests          # router, engine, LLM guard rails, Hindi routing
    cd frontend && CI=true npm test -- --watchAll=false

## Rebuilding the knowledge base

    cd backend
    python3 scripts/generate_legal_data.py     # writes data/legal_dataset.jsonl
    python3 scripts/build_kb.py                # writes data/kb.json and data/kb_embeddings.npy
    python3 scripts/eval_semantic.py           # checks legal queries still score above non-legal ones

Update `KB_FACTS` in `frontend/src/config.js` afterwards, and re-check the items marked [M] in `backend/SOURCES.md`.

## Limits

- Central law only. States differ on procedure, fees and e-FIR.
- Hindi: the interface and four example answers are written in Hindi. Other Hindi answers are written by an
  LLM from the reviewed English text when the service is available.
- Romanised Hindi ("chori ho gayi") is not recognised yet.
- Scholarship amounts and deadlines come from a hand-kept list and need checking on the official portal.
- The free Render instance sleeps after 15 idle minutes; a keep-alive ping reduces but does not remove cold starts.

## License

MIT
