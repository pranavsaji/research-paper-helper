# Research Paper Helper

## Architecture: WAT Framework
This project follows the WAT (Workflows, Agents, Tools) architecture.
- **Layer 1 Workflows** — `backend/workflows/*.md` — SOPs for each pipeline stage
- **Layer 2 Agents** — `backend/agents/*.py` — LLM reasoning layer (Claude API)
- **Layer 3 Tools** — `backend/tools/*.py` — Deterministic execution scripts

## Running the Project
```bash
# First time: copy .env.example → .env and add your API key
cp .env.example .env

# Then start both servers:
./start.sh

# Or manually:
cd backend && python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
uvicorn main:app --reload --port 8000

cd frontend && npm install && npm run dev
```

## Key Files
| File | Role |
|------|------|
| `backend/orchestrator.py` | State machine — coordinates all agents, SSE streaming |
| `backend/main.py` | FastAPI routes + CORS |
| `backend/agents/` | 10 Claude-powered agent modules |
| `backend/tools/` | 10 deterministic scripts (search, parse, vector, latex) |
| `backend/templates/` | Jinja2 LaTeX templates (ieee, neurips, acm, imrad, apa) |
| `backend/workflows/` | Markdown SOPs for each pipeline phase |
| `frontend/app/page.tsx` | Landing page with topic input |
| `frontend/app/research/page.tsx` | Pipeline view (agent timeline + papers + ideas) |
| `frontend/app/paper/page.tsx` | Paper writing view (streaming sections + export) |

## Environment Variables
```
ANTHROPIC_API_KEY=        # Required
SEMANTIC_SCHOLAR_API_KEY= # Optional — increases rate limit
PUBMED_API_KEY=           # Optional — biomedical domains
```

## API Routes
| Method | Route | Description |
|--------|-------|-------------|
| POST | /api/research/start | Start pipeline (SSE stream) |
| GET | /api/research/{id}/papers | Get discovered papers |
| POST | /api/research/{id}/upload | Upload user PDF |
| GET | /api/research/{id}/ideas | Get generated ideas |
| POST | /api/research/{id}/select | Select idea + start writing (SSE) |
| POST | /api/research/{id}/feedback | Submit section feedback (SSE) |
| GET | /api/research/{id}/venues | Get venue recommendations |
| GET | /api/research/{id}/export | Get output file paths |
| GET | /api/research/{id}/download/{type} | Download latex/pdf/bibtex |

## Models Used
- `claude-sonnet-4-6` — Topic analysis, best practices, venue recommendation, outline, review, feedback
- `claude-opus-4-7` — Synthesis, idea generation, writing (maximum quality)

## Output Location
Papers are saved to `outputs/<topic-slug>/<timestamp>/` with `.tex`, `.pdf`, `.bib`, `metadata.json`.

## Adding a New Tool
1. Create `backend/tools/my_tool.py` with a single clear function
2. Import and use it in the relevant agent or orchestrator
3. Update the relevant workflow markdown SOP

## Adding a New Format Template
1. Create `backend/templates/<format>.tex.j2` using Jinja2 syntax
2. Use `<< variable >>` for output, `<% block %>` for logic
3. Add the format to `DOMAIN_FORMAT_MAP` in `agents/topic_analyst.py`
