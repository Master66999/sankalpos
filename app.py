"""SankalpOS — Unified Personal Life & Exam Mastery OS (Tracks 01 + 04 + 05 · :8010)."""

from __future__ import annotations

import io
import json
import os
import re
from pathlib import Path
from typing import Any, List, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sarvamai import SarvamAI

import database as db

APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "static"

LANGS = {
    "hi-IN": "Hindi", "ta-IN": "Tamil", "te-IN": "Telugu", "bn-IN": "Bengali",
    "mr-IN": "Marathi", "kn-IN": "Kannada", "gu-IN": "Gujarati", "ml-IN": "Malayalam", "pa-IN": "Punjabi",
}


def _load_env(path: Path) -> None:
    if not path.is_file():
        return
    try:
        for ln in path.read_text(encoding="utf-8").splitlines():
            ln = ln.strip()
            if ln and not ln.startswith("#") and "=" in ln:
                k, v = ln.split("=", 1)
                if k.strip():
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    except OSError:
        pass


_load_env(APP_DIR / ".env")
_load_env(APP_DIR.parent / ".env")
db.init_db()


def _key() -> Optional[str]:
    return os.environ.get("SARVAM_API_KEY", "").strip() or None


def _client() -> SarvamAI:
    k = _key()
    if not k:
        raise RuntimeError("SARVAM_API_KEY not configured.")
    return SarvamAI(api_subscription_key=k)


def _clean_err(exc: Exception) -> str:
    m = str(exc) or exc.__class__.__name__
    k = _key()
    if k and k in m:
        m = m.replace(k, "[REDACTED]")
    return re.sub(r"sk_[A-Za-z0-9_]{8,}", "[REDACTED]", m)[:220]


def _extract(resp: Any) -> str:
    ch = getattr(resp, "choices", None) or []
    txt = str(getattr(getattr(ch[0], "message", None), "content", "") or "") if ch else ""
    return re.sub(r"<think>[\s\S]*?</think>", "", txt, flags=re.I).strip()


def _parse_json(raw: str) -> dict[str, Any]:
    c = raw.strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", c, flags=re.I)
    if m:
        c = m.group(1).strip()
    try:
        d = json.loads(c)
        return d if isinstance(d, dict) else {}
    except Exception:
        a, b = c.find("{"), c.rfind("}")
        if a != -1 and b > a:
            try:
                d = json.loads(c[a : b + 1])
                return d if isinstance(d, dict) else {}
            except Exception:
                return {}
        return {}


class DistillIn(BaseModel):
    subject_id: str = "subj_polity"
    title: str = Field(..., min_length=1, max_length=200)
    raw_text: str = Field(..., min_length=10, max_length=12000)


class TaskIn(BaseModel):
    subject_id: Optional[str] = "subj_polity"
    title: str = Field(..., min_length=1, max_length=220)
    notes: str = ""
    estimate_min: int = Field(default=25, ge=5, le=240)
    energy: str = "medium"


class TaskPatch(BaseModel):
    status: Optional[str] = None
    title: Optional[str] = None


class ReviewIn(BaseModel):
    quality: int = Field(..., ge=0, le=5)


class SessionIn(BaseModel):
    subject_id: Optional[str] = None
    minutes: int = Field(default=25, ge=1, le=240)


class DrillIn(BaseModel):
    weak_axis: str = "Speaking"
    cliff_concept: str = ""


class AskIn(BaseModel):
    question: str = Field(..., min_length=3, max_length=800)


class SpeakIn(BaseModel):
    text: str = Field(..., min_length=1, max_length=1500)
    language_code: str = "en-IN"
    speaker: str = "shubh"


class TranslateIn(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)
    target_language_code: str = "hi-IN"


app = FastAPI(title="SankalpOS — Study & Mastery Fusion OS", version="1.0.0")


@app.middleware("http")
async def no_cache(request, call_next):
    r = await call_next(request)
    if request.url.path in ("/", "/index.html") or request.url.path.endswith((".css", ".js")):
        r.headers["Cache-Control"] = "no-store, must-revalidate"
    return r


@app.get("/favicon.ico")
def favicon():
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect width="24" height="24" rx="6" fill="#3730A3"/><path d="M12 5L19 9L12 13L5 9Z" fill="#FDBA74"/><path d="M7 11.5V16L12 19L17 16V11.5L12 14.5Z" fill="#FFFFFF"/></svg>'
    return Response(content=svg, media_type="image/svg+xml")


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "app": "SankalpOS",
        "fused_tracks": ["01 Vākya Vault", "04 GuruMantra Studio", "05 Kārya Executive"],
        "key_configured": bool(_key()),
        "languages": LANGS,
    }


@app.get("/api/overview")
def overview():
    return db.get_overview()


@app.get("/api/fusion/decay")
def decay():
    return db.compute_decay()


@app.get("/api/fusion/radar")
def radar():
    return db.compute_radar()


@app.get("/api/fusion/sequence")
def sequence(energy: str = "medium"):
    return db.compute_sequence(energy)


@app.get("/api/fusion/battle-plan")
def battle_plan(energy: str = "medium"):
    return db.get_battle_plan(energy)


@app.post("/api/ai/distill")
def distill(p: DistillIn):
    sys_p = (
        "You are SankalpOS, a calm Indian exam & mastery architect. Return ONLY valid JSON:\n"
        '{"summary":"2-3 crisp sentences","takeaways":["3-4 bullets"],"feynman":"vivid simple analogy",'
        '"flashcards":[{"front":"Q","back":"A"},{"front":"Q","back":"A"},{"front":"Q","back":"A"}],'
        '"next_task":{"title":"actionable 20-min practice task","estimate_min":20,"starter_step":"90s first step"}}'
    )
    try:
        resp = _client().chat.completions(
            model="sarvam-105b-conversations",
            messages=[{"role": "system", "content": sys_p}, {"role": "user", "content": f"Title: {p.title}\n\n{p.raw_text}"}],
            temperature=0.35, max_tokens=1400,
        )
        d = _parse_json(_extract(resp))
    except Exception as exc:
        return JSONResponse(status_code=502, content={"error": "Distillation failed.", "detail": _clean_err(exc)})

    now = db.utc_now()
    nid = db.new_id("note")
    summary = str(d.get("summary") or p.raw_text[:280])
    takes = [str(x) for x in (d.get("takeaways") or [])][:5]
    fey = str(d.get("feynman") or summary)
    cards_created = 0
    with db.get_conn() as conn:
        conn.execute("INSERT INTO notes VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (nid, p.subject_id, p.title, p.raw_text, summary, json.dumps(takes), fey, now))
        db._fts(conn, "note", nid, p.subject_id, p.title, f"{p.raw_text} {summary} {fey}")
        for c in (d.get("flashcards") or [])[:4]:
            if isinstance(c, dict) and c.get("front") and c.get("back"):
                cid = db.new_id("card")
                conn.execute("INSERT INTO flashcards VALUES (?, ?, ?, ?, ?, 2.5, 1, 0, 0, ?, NULL, ?)", (cid, p.subject_id, nid, c["front"], c["back"], now, now))
                db._fts(conn, "flashcard", cid, p.subject_id, c["front"], f"{c['front']} {c['back']}")
                cards_created += 1
        nt = d.get("next_task") if isinstance(d.get("next_task"), dict) else None
        task_title = ""
        if nt and nt.get("title"):
            task_title = str(nt["title"])
            tid = db.new_id("task")
            conn.execute("INSERT INTO tasks VALUES (?, ?, ?, ?, ?, 'medium', 0.84, 'open', ?, ?, NULL)",
                         (tid, p.subject_id, task_title, f"Auto-created from {p.title}", int(nt.get("estimate_min") or 20), str(nt.get("starter_step") or "Start for 90 seconds."), now))
            db._fts(conn, "task", tid, p.subject_id, task_title, f"Auto-created from {p.title}")
    return {"note_id": nid, "title": p.title, "summary": summary, "takeaways": takes, "feynman": fey, "cards_created": cards_created, "task_created": task_title}


@app.post("/api/ai/drill")
def drill(p: DrillIn):
    try:
        resp = _client().chat.completions(
            model="sarvam-105b-conversations",
            messages=[
                {"role": "system", "content": "Create a crisp 5-minute targeted 'Sankalp Boss Drill' with 3 numbered micro-challenges attacking the weak skill axis and fading concept. Plain text."},
                {"role": "user", "content": f"Weak BKT axis: {p.weak_axis}\nFading concept: {p.cliff_concept or 'Core topic'}"},
            ],
            temperature=0.5, max_tokens=450,
        )
        return {"drill": _extract(resp), "weak_axis": p.weak_axis}
    except Exception as exc:
        return JSONResponse(status_code=502, content={"error": "Drill generation failed.", "detail": _clean_err(exc)})


@app.post("/api/ai/ask")
def ask_rag(p: AskIn):
    hits = db.search_all(p.question, limit=6)
    ctx = "\n\n".join(f"[{i+1}] {h['title']} ({h['kind']}): {re.sub(r'<[^>]+>', '', h['snippet'])}" for i, h in enumerate(hits))
    try:
        resp = _client().chat.completions(
            model="sarvam-105b-conversations",
            messages=[
                {"role": "system", "content": "You are SankalpOS study librarian. Answer concisely using ONLY the retrieved notes below, citing [1], [2]. End with one concrete next study step."},
                {"role": "user", "content": f"Question: {p.question}\n\nRetrieved:\n{ctx or 'No exact matches.'}"},
            ],
            temperature=0.3, max_tokens=600,
        )
        return {"answer": _extract(resp), "citations": hits}
    except Exception as exc:
        return JSONResponse(status_code=502, content={"error": "RAG synthesis failed.", "detail": _clean_err(exc)})


@app.post("/api/ai/translate")
def translate(p: TranslateIn):
    if p.target_language_code not in LANGS:
        return JSONResponse(status_code=400, content={"error": "Unsupported language."})
    try:
        resp = _client().text.translate(input=p.text[:1500], source_language_code="en-IN", target_language_code=p.target_language_code, model="mayura:v1")
        return {"translated_text": str(getattr(resp, "translated_text", "") or "").strip(), "language": LANGS[p.target_language_code]}
    except Exception as exc:
        return JSONResponse(status_code=502, content={"error": "Translation failed.", "detail": _clean_err(exc)})


@app.post("/api/ai/speak")
def speak(p: SpeakIn):
    text = p.text.strip()[:1200]
    h = db.audio_hash(text, p.language_code, p.speaker)
    with db.get_conn() as conn:
        row = conn.execute("SELECT audio_base64 FROM audio_cache WHERE hash_key = ?", (h,)).fetchone()
        if row:
            return {"audio_base64": row["audio_base64"], "cache_hit": True}
    try:
        resp = _client().text_to_speech.convert(text=text, language_code=p.language_code, speaker=p.speaker, model="bulbul:v3", output_audio_codec="wav")
        b64 = (getattr(resp, "audios", None) or [None])[0]
        if not b64:
            raise RuntimeError("No audio returned.")
        with db.get_conn() as conn:
            conn.execute("INSERT OR REPLACE INTO audio_cache VALUES (?, ?, ?, ?, ?, ?)", (db.new_id("aud"), h, p.language_code, p.speaker, b64, db.utc_now()))
        return {"audio_base64": b64, "cache_hit": False}
    except Exception as exc:
        return JSONResponse(status_code=502, content={"error": "TTS failed.", "detail": _clean_err(exc)})


@app.post("/api/ai/dictate")
async def dictate(file: UploadFile = File(...)):
    data = await file.read()
    if not data:
        return JSONResponse(status_code=400, content={"error": "Empty audio."})
    try:
        resp = _client().speech_to_text.transcribe(file=(file.filename or "note.webm", io.BytesIO(data), file.content_type or "audio/webm"), model="saaras:v4", mode="codemix")
        return {"transcript": str(getattr(resp, "transcript", "") or "").strip()}
    except Exception as exc:
        return JSONResponse(status_code=502, content={"error": "Transcription failed.", "detail": _clean_err(exc)})


@app.post("/api/flashcards/{card_id}/review")
def review_card(card_id: str, p: ReviewIn):
    try:
        return db.review_sm2(card_id, p.quality)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.post("/api/tasks")
def add_task(p: TaskIn):
    now = db.utc_now()
    tid = db.new_id("task")
    with db.get_conn() as conn:
        conn.execute("INSERT INTO tasks VALUES (?, ?, ?, ?, ?, ?, 0.80, 'open', 'Open your notes and write the first bullet.', ?, NULL)",
                     (tid, p.subject_id, p.title.strip(), p.notes.strip(), p.estimate_min, p.energy, now))
        db._fts(conn, "task", tid, p.subject_id or "", p.title.strip(), p.notes.strip())
    return {"id": tid, "title": p.title}


@app.patch("/api/tasks/{task_id}")
def patch_task(task_id: str, p: TaskPatch):
    with db.get_conn() as conn:
        if p.status == "done":
            conn.execute("UPDATE tasks SET status='done', completed_at=? WHERE id=?", (db.utc_now(), task_id))
            conn.execute("INSERT INTO study_sessions VALUES (?, NULL, 15, 25, 0, ?, ?)", (db.new_id("ses"), db.today_str(), db.utc_now()))
        elif p.status == "open":
            conn.execute("UPDATE tasks SET status='open', completed_at=NULL WHERE id=?", (task_id,))
        if p.title:
            conn.execute("UPDATE tasks SET title=? WHERE id=?", (p.title.strip(), task_id))
    return {"ok": True}


@app.delete("/api/tasks/{task_id}")
def del_task(task_id: str):
    with db.get_conn() as conn:
        conn.execute("DELETE FROM sankalp_fts WHERE entity_id = ?", (task_id,))
        conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    return {"deleted": True}


@app.post("/api/sessions")
def log_session(p: SessionIn):
    with db.get_conn() as conn:
        conn.execute("INSERT INTO study_sessions VALUES (?, ?, ?, ?, 0, ?, ?)", (db.new_id("ses"), p.subject_id, p.minutes, p.minutes * 2, db.today_str(), db.utc_now()))
    return {"ok": True, "minutes": p.minutes}


@app.get("/api/search")
def search(q: str):
    return {"results": db.search_all(q)}


@app.get("/api/export/markdown")
def export_md():
    return PlainTextResponse(content=db.export_markdown(), headers={"Content-Disposition": 'attachment; filename="sankalpos-handbook.md"'})



from indic_api import router as indic_router
app.include_router(indic_router)

if STATIC_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8010)
