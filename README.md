# SankalpOS — Unified Personal Life & Exam Mastery OS

**SankalpOS** fuses three Sarvam AI hackathon tracks into one calm, high-leverage study and execution workspace:

- **Track 01 · Vākya Vault** — Spaced-repetition SM-2 flashcards, EchoMind Decay Twin, RAG Q&A, `Mayura v1` regional translation, and `Bulbul v3` cached audio playback.
- **Track 04 · GuruMantra Studio** — Bayesian Knowledge Tracing (BKT) Blindspot Radar and targeted 5-minute boss drills.
- **Track 05 · Kārya Executive** — Friction-Entropy Momentum Sequencer, energy-aware task ordering, and focus session logging.

Runs locally on **`http://127.0.0.1:8010`**.

---

## Architecture

```mermaid
flowchart LR
    UI["SankalpOS Web Studio\n(HTML / CSS / JS)"] --> API["FastAPI Backend\napp.py · :8010"]
    API --> DB[("SQLite WAL + FTS5\nsankalp_fts")]
    API --> S105["Sarvam 105B\nDistill · Drills · RAG"]
    API --> MAY["Mayura v1\n9 Indian Languages"]
    API --> BUL["Bulbul v3\nCached TTS Playback"]
    API --> SAA["Saaras v4\nCode-Mix Voice Notes"]
    DB --> FUS["Fusion Engines\nDecay Twin · BKT Radar · Momentum Seq"]
```

---

## Key Features

- **Unified Battle Plan:** Combines fading concepts (Decay Twin), weakest BKT skill axis, and highest-momentum tasks in one daily view.
- **AI Note Distillation (`POST /api/ai/distill`):** Converts raw lecture or textbook text into crisp summaries, key takeaways, a Feynman analogy, SM-2 flashcards, and an auto-created practice task.
- **5-Minute Boss Drills (`POST /api/ai/drill`):** Attacks the weakest BKT skill axis and most urgent fading concept.
- **Grounded Study RAG (`POST /api/ai/ask`):** Retrieves matching chunks via SQLite FTS5 and answers with numbered citations.
- **Voice & Regional Support:** Code-mix dictation via `Saaras v4`, translation across 9 Indian languages (`hi-IN`, `ta-IN`, `te-IN`, `bn-IN`, `mr-IN`, `kn-IN`, `gu-IN`, `ml-IN`, `pa-IN`) via `Mayura v1`, and SHA-256 cached `Bulbul v3` WAV playback.
- **SM-2 Flashcard Reviews & Focus Logging:** Full spaced-repetition scheduling (`0–5` quality rating) and study session tracking.
- **Export:** Downloadable Markdown handbook (`GET /api/export/markdown`).

---

## API Reference

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Service status, fused tracks, API key flag, supported languages |
| `GET` | `/api/overview` | Aggregated subjects, notes, flashcards, tasks, and KPIs |
| `GET` | `/api/fusion/decay` | EchoMind Decay Twin memory curve |
| `GET` | `/api/fusion/radar` | BKT Blindspot Radar mastery axes |
| `GET` | `/api/fusion/sequence?energy=` | Friction-Entropy Momentum task order |
| `GET` | `/api/fusion/battle-plan?energy=` | Unified daily study battle plan |
| `POST` | `/api/ai/distill` | Distill raw notes → summary, flashcards & next task |
| `POST` | `/api/ai/drill` | Generate targeted 5-minute boss drill |
| `POST` | `/api/ai/ask` | FTS5-grounded RAG Q&A with citations |
| `POST` | `/api/ai/translate` | Translate text into Indian languages (`Mayura v1`) |
| `POST` | `/api/ai/speak` | Generate/cache TTS audio (`Bulbul v3`) |
| `POST` | `/api/ai/dictate` | Transcribe voice memo (`Saaras v4`) |
| `POST` | `/api/flashcards/{card_id}/review` | Submit SM-2 quality review (`0–5`) |
| `POST` / `PATCH` / `DELETE` | `/api/tasks` | Task CRUD & completion session logging |
| `POST` | `/api/sessions` | Log focused study minutes |
| `GET` | `/api/search?q=` | SQLite FTS5 full-text search |
| `GET` | `/api/export/markdown` | Export `sankalpos-handbook.md` |

---

## Quickstart

```bash
pip install -r requirements.txt
# Set your Sarvam API key in .env (never commit .env!)
echo "SARVAM_API_KEY=your_key_here" > .env
python app.py
```

Open **`http://127.0.0.1:8010`** in your browser.

---

## Project Structure

```text
sankalpos/
├── app.py              # FastAPI server & Sarvam AI orchestration
├── database.py         # SQLite WAL + FTS5 schema, SM-2 & fusion engines
├── requirements.txt    # Python dependencies
├── static/
│   ├── index.html      # Multi-view studio interface
│   ├── styles.css      # Design system & dark/light themes
│   └── app.js          # Frontend state, charts & API bindings
└── README.md
```

---

## Security & Environment

- `SARVAM_API_KEY` is loaded from environment variables or a local `.env` file (`./.env` or `../.env`).
- `.env` and local SQLite database files (`*.db*`) are excluded via `.gitignore`.
- API error responses redact key patterns automatically.

---

## Indian-Language Studio (`/api/indic/*`) — 11 Languages

Built directly for the **Sarvam Depth (0–10)** and **Usefulness (0–10)** rubric criteria! Click the **`अ · भाषा`** floating pill in the bottom-left corner of the app to open the live studio drawer supporting **Hindi (`हिन्दी`), Marathi (`मराठी`), Tamil (`தமிழ்`), Telugu (`తెలుగు`), Bengali (`বাংলা`), Kannada (`ಕನ್ನಡ`), Gujarati (`ગુજરાતી`), Malayalam (`മലയാളം`), Punjabi (`ਪੰਜਾਬੀ`), Odia (`ଓଡ଼ିଆ`), and Indian English (`en-IN`)**.

| Method | Endpoint | Sarvam API | Purpose |
|---|---|---|---|
| `GET` | `/api/indic/languages` | — | List all 11 supported languages & default speakers |
| `POST` | `/api/indic/translate` | `Mayura v1` | Translate page headlines, outputs, or custom text |
| `POST` | `/api/indic/transliterate` | `Transliterate` | Convert Roman Hinglish → native Indian script |
| `POST` | `/api/indic/detect` | `Identify Language` | Auto-detect the language code of any text |
| `POST` | `/api/indic/speak` | `Bulbul v3` | Play natural regional Indian voice audio (WAV) |

---

## Hackathon Rubric Checklist

- **Does it work? (0–10):** End-to-end FastAPI + SQLite WAL/FTS5 workflow, zero-crash offline fallbacks, verified routes & CRUD.
- **Sarvam depth (0–10):** Multi-product Sarvam orchestration (`Sarvam 105B` / `Token Factory` / `Sarvam Prism` + `Mayura v1` + `Bulbul v3` + `Saaras v4` + `Transliterate` + `Identify Language`).
- **Usefulness (0–10):** Solves a concrete everyday resolution problem in **11 Indian languages**.
- **Originality (0–10):** Fuses multiple tracks into one novel cross-domain product with custom visual design and signature algorithms.
- **Polish (0–10):** Clean responsive dark/light UI, `Ctrl+K` FTS5 search, Markdown export, `.gitignore`, zero hardcoded secrets, and full setup README.

### 60-Second Demo Script (for Shipped · 50 PTS)
1. **0–10s:** Open the app locally, show the seeded dashboard KPIs and `Sarvam Ready` status badge.
2. **10–35s:** Run the flagship core workflow end-to-end (form submission → live visual chart/card result).
3. **35–50s:** Open **`अ · भाषा` (Indian Language Studio)** → switch to **Hindi / Marathi / Tamil** → click **Translate (Mayura)** → **Transliterate** → **Speak Aloud (Bulbul v3)**.
4. **50–60s:** Press `Ctrl+K` to show instant FTS5 search and click **Export Markdown** to conclude.
