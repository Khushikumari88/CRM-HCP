# AI-First CRM HCP Module — Log Interaction Screen

An AI-powered Customer Relationship Management (CRM) module for **Healthcare Professional (HCP)** interaction logging, designed for pharmaceutical field representatives. Reps can log visits, calls, emails, and conference interactions via a **structured form** or a **conversational AI chat** powered by **LangGraph** and **Groq LLMs**.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                     React + Redux Frontend                       │
│  ┌──────────────┐  ┌──────────────────┐  ┌──────────────────┐ │
│  │ HCP Selector │  │ Structured Form  │  │  AI Chat (Groq)  │ │
│  └──────────────┘  └──────────────────┘  └──────────────────┘ │
└────────────────────────────┬────────────────────────────────────┘
                             │ REST API
┌────────────────────────────▼────────────────────────────────────┐
│                      FastAPI Backend                             │
│  ┌─────────────┐  ┌──────────────┐  ┌─────────────────────────┐ │
│  │ HCP Router  │  │ Interactions │  │  LangGraph Agent Graph  │ │
│  └─────────────┘  └──────────────┘  └───────────┬─────────────┘ │
│                                                    │              │
│                              ┌─────────────────────▼──────────┐  │
│                              │  Groq LLM (gemma2-9b-it)       │  │
│                              │  + llama-3.3-70b (context)     │  │
│                              └─────────────────────┬──────────┘  │
│                                                    │ Tool Calls   │
│  ┌─────────────────────────────────────────────────▼──────────┐  │
│  │  Tools: log_interaction, edit_interaction, search_hcp,     │  │
│  │         get_interaction_history, suggest_follow_up,        │  │
│  │         get_product_info                                   │  │
│  └────────────────────────────────────────────────────────────┘  │
└────────────────────────────┬────────────────────────────────────┘
                             │
                    ┌────────▼────────┐
                    │   PostgreSQL    │
                    │  (hcps,         │
                    │   interactions) │
                    └─────────────────┘
```

## LangGraph Agent Role

The LangGraph agent acts as an **intelligent orchestration layer** between field reps and the CRM database. Rather than forcing reps through rigid forms, the agent:

1. **Understands natural language** — reps describe interactions conversationally ("Had a lunch meeting with Dr. Chen about Cardiovax formulary status").
2. **Decides which tools to invoke** — searches for HCPs, retrieves history, logs or edits interactions, fetches product info, or suggests follow-ups.
3. **Extracts structured data via LLM** — when `log_interaction` or `edit_interaction` runs, Groq's `gemma2-9b-it` parses free-text notes into typed fields (products, topics, sentiment, follow-up dates) and generates CRM-ready summaries.
4. **Maintains a tool-calling loop** — the graph cycles between an `agent` node (LLM reasoning) and a `tools` node (execution) until the task is complete.

### LangGraph State Graph

```
  START → agent → [has tool calls?] → tools → agent → ... → extract → END
                      ↓ no
                    extract → END
```

- **agent**: Binds Groq LLM with all CRM tools; produces assistant messages or tool call requests.
- **tools**: Executes the requested tool(s) against the PostgreSQL session.
- **extract**: Parses tool results to surface the logged `interaction_id` back to the UI.

## Agent Tools (6 total)

| Tool | Purpose |
|------|---------|
| **`log_interaction`** | Creates a new interaction record. Accepts `hcp_id`, `raw_notes`, and optional metadata. Uses the LLM to **summarize notes**, **extract entities** (products, topics, sentiment), and **detect follow-up needs**. Persists to PostgreSQL. |
| **`edit_interaction`** | Modifies an existing interaction by `interaction_id`. Supports field-level updates. When `raw_notes` change or `re_summarize=True`, re-runs LLM extraction to refresh `ai_summary` and derived fields. |
| **`search_hcp`** | Searches HCPs by name, specialty, institution, or NPI. Used when the rep mentions a doctor without selecting one first. |
| **`get_interaction_history`** | Retrieves recent interactions for an HCP to give the agent (and rep) context before logging or suggesting actions. |
| **`suggest_follow_up`** | Analyzes interaction history using `llama-3.3-70b-versatile` (longer context) and returns prioritized follow-up recommendations. |
| **`get_product_info`** | Returns approved talking points, indications, and contraindications for portfolio products — keeps reps compliant during discussions. |

### Log Interaction Tool — Detail

```python
# Rep says: "30-min office visit. Discussed Cardiovax with Dr. Chen.
#            Positive on efficacy data. Wants formulary review by Q3.
#            Follow up in 2 weeks."

log_interaction(
    hcp_id=1,
    raw_notes="30-min office visit. Discussed Cardiovax...",
    interaction_type="visit",
    duration_minutes=30
)
```

The tool internally:
1. Calls Groq `gemma2-9b-it` with a structured extraction prompt.
2. Parses JSON output: `interaction_type`, `products_discussed`, `key_topics`, `sentiment`, `outcome`, `follow_up_required`, `follow_up_date`, `ai_summary`.
3. Writes a complete `interactions` row with `source="chat"`.

### Edit Interaction Tool — Detail

```python
edit_interaction(
    interaction_id=42,
    raw_notes="Updated: Dr. Chen confirmed formulary submission for Cardiovax.",
    re_summarize=True
)
```

Re-extracts entities from updated notes, refreshes the AI summary, and preserves audit timestamps (`updated_at`).

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, Redux Toolkit, Vite |
| Font | Google Inter |
| Backend | Python 3.11+, FastAPI |
| AI Framework | LangGraph |
| LLM Provider | Groq (`gemma2-9b-it`, `llama-3.3-70b-versatile`) |
| Database | PostgreSQL (MySQL-compatible SQLAlchemy models) |
| ORM | SQLAlchemy 2.0 |

## Prerequisites

- **Docker** (for PostgreSQL) or a local Postgres instance
- **Python 3.9+** (3.11+ recommended)
- **Node.js 18+**
- **Groq API key** — create one at [console.groq.com/keys](https://console.groq.com/keys)

## Quick Start

### 1. Start the database

```bash
docker compose up -d
```

### 2. Configure the backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and set your Groq API key:

```
GROQ_API_KEY=gsk_your_key_here
```

### 3. Run the API

```bash
uvicorn main:app --reload --port 8000
```

API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

### 4. Run the frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173)

On first load, the app seeds three sample HCPs (Cardiology, Oncology, Endocrinology).

## Using the Log Interaction Screen

### Structured Form Mode
1. Select an HCP from the left sidebar.
2. Fill in interaction type, date, products, topics, and free-text notes.
3. Click **AI Summarize** to preview the Groq-generated summary before saving.
4. Click **Log Interaction** — data is persisted with LLM-enriched fields.

### AI Chat Mode
1. Select an HCP, then switch to the **AI Chat** tab.
2. Describe the interaction naturally, e.g.:
   > "I visited Dr. Chen for 45 minutes. We reviewed Cardiovax Phase III data. She's positive but needs formulary approval. Follow up in two weeks."
3. The LangGraph agent will call `log_interaction` (and other tools as needed).
4. Logged interactions appear in the right-hand **Interaction History** panel.

### Editing
Click **Edit** on any history item to load it into the structured form. Updates trigger re-summarization when notes change.

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/hcps` | List/search HCPs |
| `POST` | `/api/interactions` | Create interaction (form path) |
| `PATCH` | `/api/interactions/{id}` | Update interaction |
| `POST` | `/api/agent/chat` | LangGraph conversational agent |
| `POST` | `/api/agent/summarize` | Standalone note summarization |
| `POST` | `/api/agent/seed` | Seed sample HCP data |

## Project Structure

```
CRM-HCP/
├── README.md
├── docker-compose.yml
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   └── app/
│       ├── agent/
│       │   ├── graph.py      # LangGraph state machine
│       │   ├── tools.py      # 6 CRM agent tools
│       │   └── llm.py        # Groq client factory
│       ├── models/           # SQLAlchemy ORM
│       ├── schemas/          # Pydantic DTOs
│       └── routers/          # FastAPI routes
└── frontend/
    └── src/
        ├── components/       # Log Interaction UI
        ├── slices/           # Redux state
        └── api.js            # API client
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql://crm_user:crm_password@localhost:5432/crm_hcp` | Postgres connection |
| `GROQ_API_KEY` | — | **Required.** Groq API token |
| `GROQ_MODEL` | `gemma2-9b-it` | Primary model for tool-calling & extraction |
| `GROQ_CONTEXT_MODEL` | `llama-3.3-70b-versatile` | Larger model for follow-up suggestions |
| `CORS_ORIGINS` | `http://localhost:5173` | Allowed frontend origins |

## License

MIT — for demonstration and evaluation purposes.
