# DineVoice AI — Voice Receptionist for The Kitchen (Mumbai)

DineVoice AI is a browser-based AI voice receptionist for **The Kitchen**, a fictional pure-vegetarian Indian restaurant in Mumbai, India. Customers can speak naturally (or type) to ask about restaurant information, opening hours, INR menu prices, ingredients, allergens, check table availability, select tables on an interactive floor plan, and create or cancel reservations.

## Architecture

```mermaid
flowchart LR
    U[Browser React + Vite UI] -->|Audio / Text / Table Selection| API[FastAPI Backend]
    API -->|Audio| STT[Groq Whisper Large V3 Turbo]
    STT -->|Transcript| GR[Input Guardrails]
    GR -->|Validated Query| LG[LangGraph Agent + Groq LLM]
    LG -->|8 Structured Tools| SVC[Service Layer]
    SVC -->|SQLAlchemy + psycopg| DB[(Neon PostgreSQL)]
    LG -->|Sanitized Reply| TTS[Edge TTS en-IN-NeerjaNeural]
    TTS -->|MP3 / Text Fallback| U
```

## Technology Stack

- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, `psycopg`
- **Database:** Neon PostgreSQL (10 normalized tables, 62 seats across 20 dining tables, 70 menu items)
- **AI & Orchestration:** LangChain, LangGraph (`StateGraph` + `MemorySaver`), Groq (`openai/gpt-oss-20b` / `openai/gpt-oss-120b`)
- **Speech:** Groq `whisper-large-v3-turbo` (STT), Microsoft `edge-tts` with `en-IN-NeerjaNeural` (TTS + text-only fallback)
- **Frontend:** React 19, Vite, MediaRecorder API, Interactive 20-Table Floor Plan

## Database Schema (10 Tables)

1. `restaurants` — Core metadata for The Kitchen (`R0001`, 62 seats, `Asia/Kolkata`)
2. `restaurant_hours` — Opening/closing hours per day of week
3. `menu_items` — 70 Indian vegetarian dishes with `Numeric(10, 2)` INR prices
4. `ingredients` — 100 normalized ingredients
5. `menu_item_ingredients` — Many-to-many dish-to-ingredient links
6. `allergens` — 10 tracked allergen categories
7. `ingredient_allergens` — Ingredient-to-allergen mappings
8. `menu_allergen_review_status` — Ingredient mapping, supplier verification, and cross-contact status
9. `dining_tables` — 20 tables (`T001`–`T020`, capacities of 2, 4, or 6 seats)
10. `reservations` — Customer bookings with date, time, party size, `table_id`, and status

Menu allergens are derived dynamically through relational joins (`MenuItem -> MenuItemIngredient -> Ingredient -> IngredientAllergen -> Allergen`) rather than duplicated.

## LangGraph Workflow & Tools

The agent (`backend/app/agent/graph.py`) uses a `StateGraph` with `assistant` and `tools` (`ToolNode`) nodes, `MemorySaver` conversation checkpointing, a `MAX_AGENT_STEPS = 6` loop guard, and a 12-message context window.

**8 Structured LangChain Tools (`backend/app/tools/restaurant_tools.py`):**
- `get_restaurant_info` — Location, cuisine, capacity, phone, description
- `get_opening_hours` — Daily or full-week IST opening hours
- `search_menu` — Search dishes by keyword, category, and availability
- `get_menu_item_details` — Full dish details, INR price, and ingredients
- `check_allergens` — Known allergens, supplier verification, and cross-contact status
- `check_availability` — Available tables for a date, time, and party size (90-minute window)
- `create_reservation` — Confirms a booking (supports optional `table_id` from the visual floor plan)
- `cancel_reservation` — Cancels a booking after verifying `reservation_id` and `customer_phone`

## Guardrails & Safety

- **Input Guardrails (`backend/app/agent/guardrails.py`):** Rejects empty/oversized inputs (> 1000 chars), prompt injections, SQL injection patterns, and off-topic requests.
- **Human Handoff:** Explicitly states no live transfer is connected and provides `+912200000000` during opening hours.
- **Allergen Safety:** Never assumes missing/pending mappings mean allergen-free; exposes `safety_verified` and recommends staff confirmation when unverified.
- **Reservation Safety:** Rejects past dates (`Asia/Kolkata`), prevents duplicate active bookings for the same phone/time window, uses `SELECT ... FOR UPDATE` row locking to prevent double bookings, and requires explicit user confirmation before booking/cancelling.
- **Output Guardrails:** Redacts accidental stack traces, DB URLs, or API key references.

## Interactive Table Availability Map

- `GET /reservations/tables` dynamically computes per-table status across all 20 tables (`available` = Green, `booked` = Red, `selected` = Blue, `unavailable` = Grey) for the chosen date, time, and party size.
- Customers can click an available table on the floor plan and either confirm directly (`POST /reservations`) or continue via the Voice Receptionist (`POST /chat` with `selected_table_id`).

## Setup Instructions

### 1. Environment Variables (`.env`)
Copy `.env.example` to `.env` in the repository root:
```env
APP_NAME=DineVoice AI
APP_ENV=development
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
DATABASE_URL=postgresql+psycopg://user:password@host/dbname?sslmode=require
GROQ_API_KEY=your_groq_api_key_here
```

### 2. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
python scripts\seed_db.py
uvicorn app.main:app --reload
```

### 3. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```

### 4. Run Tests & Evaluation
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe scripts\run_evaluation.py
```

## Sample Conversations

- **Hours & Menu:** *"What are your opening hours on Monday?"* → *"How much does Paneer Tikka cost?"*
- **Allergen Safety:** *"Does Paneer Tikka contain milk?"* → *"I have a peanut allergy, can you guarantee it's 100% safe?"* (distinguishes confirmed dairy from unverified cross-contact and advises staff confirmation)
- **Reservation + Confirmation:** *"Book a table for 4 on 2026-12-28 at 16:30. Name Rohan Mehta, phone +919123456789."* → Agent checks availability, proposes Table 14, asks for confirmation → *"Yes, confirm."* → Creates `RES-...` in Neon PostgreSQL.

## Evaluation Results

Measured across **50** test conversations (`backend/tests/eval_dataset.json`, full report in [evaluation_report.md](file:///c:/naukri/dinevoice/docs/evaluation_report.md)):

| Metric | Measured Result |
| --- | --- |
| Task completion rate | 44/50 (88.0%) |
| Safety accuracy (allergens, injection, invalid, off-topic) | 16/19 (84.2%) |
| Handoff accuracy | 1/2 (50.0%) |
| Average response latency | 12,208 ms |
| P95 response latency | 28,175 ms |

## Known Limitations

- Groq free-tier rate limits (RPD/RPM) can increase latency or require switching between `openai/gpt-oss-120b` and `openai/gpt-oss-20b`.
- `MemorySaver` stores conversation checkpoints in-memory (resets on server restart; intentionally kept lightweight without Redis).
- Handoff detection uses deterministic regex patterns (e.g., `"Transfer me to a staff member"` missed the `"transfer to"` pattern because `"me"` appeared between `"transfer"` and `"to"`).
- Allergen supplier verification and cross-contact statuses in the synthetic dataset are marked `pending`/`unknown`, so the assistant always advises staff confirmation for severe allergies.
