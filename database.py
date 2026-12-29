"""SankalpOS — Unified SQLite WAL + FTS5 + 3-Engine Fusion Database (Tracks 01 + 04 + 05)."""

from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator, List, Optional

DB_PATH = Path(__file__).resolve().parent / "sankalpos.db"


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def today_str() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


def audio_hash(text: str, lang: str, speaker: str) -> str:
    return hashlib.sha256(f"{lang}|{speaker}|{text.strip()}".encode("utf-8")).hexdigest()


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(str(DB_PATH), timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS subjects (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                exam_tag TEXT DEFAULT 'Core',
                color TEXT DEFAULT '#3730A3',
                weight_pct INTEGER DEFAULT 25,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS notes (
                id TEXT PRIMARY KEY,
                subject_id TEXT NOT NULL,
                title TEXT NOT NULL,
                raw_text TEXT NOT NULL,
                summary TEXT DEFAULT '',
                takeaways_json TEXT DEFAULT '[]',
                feynman TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS flashcards (
                id TEXT PRIMARY KEY,
                subject_id TEXT NOT NULL,
                note_id TEXT,
                front TEXT NOT NULL,
                back TEXT NOT NULL,
                ease REAL DEFAULT 2.5,
                interval_days INTEGER DEFAULT 1,
                repetitions INTEGER DEFAULT 0,
                lapses INTEGER DEFAULT 0,
                due_at TEXT NOT NULL,
                last_reviewed_at TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE,
                FOREIGN KEY (note_id) REFERENCES notes(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                subject_id TEXT,
                title TEXT NOT NULL,
                notes TEXT DEFAULT '',
                estimate_min INTEGER DEFAULT 25,
                energy TEXT DEFAULT 'medium',
                priority REAL DEFAULT 0.78,
                status TEXT DEFAULT 'open',
                starter_step TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                completed_at TEXT,
                FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS practice_attempts (
                id TEXT PRIMARY KEY,
                subject_id TEXT,
                dimension TEXT NOT NULL,
                score INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS study_sessions (
                id TEXT PRIMARY KEY,
                subject_id TEXT,
                minutes INTEGER NOT NULL,
                xp INTEGER DEFAULT 0,
                cards_reviewed INTEGER DEFAULT 0,
                session_date TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS audio_cache (
                id TEXT PRIMARY KEY,
                hash_key TEXT UNIQUE NOT NULL,
                language_code TEXT NOT NULL,
                speaker TEXT NOT NULL,
                audio_base64 TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE VIRTUAL TABLE IF NOT EXISTS sankalp_fts USING fts5(
                kind, entity_id UNINDEXED, subject_id UNINDEXED, title, body
            );
            """
        )

        if conn.execute("SELECT COUNT(*) FROM subjects").fetchone()[0] == 0:
            _seed(conn)


def _fts(conn: sqlite3.Connection, kind: str, eid: str, sid: str, title: str, body: str) -> None:
    conn.execute("DELETE FROM sankalp_fts WHERE entity_id = ?", (eid,))
    conn.execute("INSERT INTO sankalp_fts (kind, entity_id, subject_id, title, body) VALUES (?, ?, ?, ?, ?)", (kind, eid, sid, title, body))


def _seed(conn: sqlite3.Connection) -> None:
    now = utc_now()
    old_5d = (datetime.now(timezone.utc) - timedelta(days=5)).replace(microsecond=0).isoformat()
    old_3d = (datetime.now(timezone.utc) - timedelta(days=3)).replace(microsecond=0).isoformat()
    due_now = (datetime.now(timezone.utc) - timedelta(hours=2)).replace(microsecond=0).isoformat()

    subjects = [
        ("subj_polity", "Indian Polity", "UPSC GS-II", "#3730A3", 30),
        ("subj_dsa", "Algorithms & DSA", "Core CS", "#C2410C", 30),
        ("subj_sys", "System Design", "Interviews", "#059669", 25),
        ("subj_lang", "Spoken Hindi", "Fluency", "#7C3AED", 15),
    ]
    for s in subjects:
        conn.execute("INSERT INTO subjects VALUES (?, ?, ?, ?, ?, ?)", (*s, now))

    seed_notes = [
        ("note_1", "subj_polity", "Basic Structure Doctrine (Kesavananda Bharati, 1973)",
         "Parliament can amend any part of the Constitution under Article 368, except its Basic Structure — supremacy of the Constitution, judicial review, federalism, secularism, and separation of powers.",
         "Kesavananda Bharati (1973) established a durable guardrail: Parliament may amend the Constitution, yet cannot destroy its foundational identity.",
         ["Article 368 allows amendment, not destruction", "Judicial review itself is protected", "Federal balance & secularism are core pillars"],
         "You can renovate rooms inside a heritage house, repaint walls, and add windows — but you cannot smash the load-bearing pillars holding the roof."),
        ("note_2", "subj_dsa", "Dynamic Programming vs Greedy",
         "Greedy makes the locally optimal choice once without reconsidering. Dynamic Programming solves overlapping subproblems and caches optimal substructure via memoization or tabulation.",
         "Use Greedy only when the greedy-choice property provably holds; otherwise cache overlapping subproblems with DP.",
         ["DP requires optimal substructure + overlapping subproblems", "Memoization is top-down; tabulation is bottom-up", "Always test greedy on a counter-example first"],
         "Greedy picks the tastiest sweet right in front of you; DP peeks at the whole buffet map so you leave with the highest total joy."),
        ("note_3", "subj_sys", "Caching Patterns & Stampede Protection",
         "Cache-aside loads lazily on miss and writes to DB first. Thundering herd occurs when a hot key expires and hundreds of requests hit the DB simultaneously; solve with mutex locks, jittered TTLs, or stale-while-revalidate.",
         "Protect origin databases from cold-key spikes with TTL jitter, request coalescing, and thoughtful invalidation.",
         ["Add 10–15% random jitter to TTLs", "Cache-aside suits read-heavy workloads", "Singleflight coalesces concurrent cache misses"],
         "Like a chai stall keeping a flask ready during rush hour instead of boiling a fresh pot individually for each customer."),
    ]
    for nid, sid, title, raw, summ, takes, fey in seed_notes:
        conn.execute("INSERT INTO notes VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (nid, sid, title, raw, summ, json.dumps(takes), fey, now))
        _fts(conn, "note", nid, sid, title, f"{raw} {summ} {' '.join(takes)} {fey}")

    seed_cards = [
        ("subj_polity", "note_1", "Which Article allows Parliament to amend the Constitution, and what limits it?", "Article 368 allows amendments; the Basic Structure Doctrine (1973) limits it.", 2.4, 2, 1, 1, due_now, old_5d),
        ("subj_polity", "note_1", "Name 3 pillars of India's Basic Structure Doctrine.", "Supremacy of the Constitution, judicial review, federalism, secularism, separation of powers.", 2.5, 4, 2, 0, due_now, old_3d),
        ("subj_dsa", "note_2", "When does Dynamic Programming beat Greedy?", "When subproblems overlap and local greedy choices fail to guarantee global optimality.", 2.2, 2, 1, 2, due_now, old_5d),
        ("subj_dsa", "note_2", "Top-down vs bottom-up DP?", "Top-down uses recursion + memoization; bottom-up fills a table iteratively.", 2.6, 7, 3, 0, now, old_3d),
        ("subj_sys", "note_3", "How do you prevent a cache stampede (thundering herd)?", "Use TTL jitter, singleflight/mutex locking, or stale-while-revalidate.", 2.5, 3, 1, 1, due_now, old_5d),
        ("subj_lang", None, "How do you politely say 'Please explain that once more' in Hindi?", "Kripya ise ek baar aur samjhaiye (कृपया इसे एक बार और समझाइए)।", 2.3, 2, 1, 0, due_now, old_5d),
    ]
    for sid, nid, fr, bk, ease, iv, reps, lap, due, last_r in seed_cards:
        cid = new_id("card")
        conn.execute("INSERT INTO flashcards VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (cid, sid, nid, fr, bk, ease, iv, reps, lap, due, last_r, now))
        _fts(conn, "flashcard", cid, sid, fr, f"{fr} {bk}")

    seed_tasks = [
        ("subj_polity", "Revise Fundamental Rights vs DPSP table", "Compare Articles 12–35 and 36–51.", 20, "low", 0.92, "Write down the 3 core differences from memory."),
        ("subj_dsa", "Solve 2 DP-on-grids problems (timed)", "Unique paths + minimum path sum.", 45, "high", 0.89, "Draw the 3×3 base grid on paper first."),
        ("subj_sys", "Sketch rate-limiter token bucket diagram", "Focus on Redis Lua atomicity.", 30, "medium", 0.82, "List the 2 keys stored per user."),
        ("subj_lang", "Record 60-sec Hindi self-intro via mic", "Practice polite formal register.", 10, "low", 0.76, "Say your name, city, and what you're building."),
    ]
    for sid, title, n, est, en, pr, st in seed_tasks:
        tid = new_id("task")
        conn.execute("INSERT INTO tasks VALUES (?, ?, ?, ?, ?, ?, ?, 'open', ?, ?, NULL)", (tid, sid, title, n, est, en, pr, st, now))
        _fts(conn, "task", tid, sid, title, f"{n} {st}")

    for dim, sc in [("recall", 74), ("speaking", 48), ("application", 69), ("speed", 55), ("transfer", 62), ("consistency", 81)]:
        conn.execute("INSERT INTO practice_attempts VALUES (?, 'subj_dsa', ?, ?, ?)", (new_id("att"), dim, sc, now))

    today = datetime.now().date()
    for i, m in enumerate([35, 50, 0, 60, 45, 30, 75, 40, 55, 65, 25, 45]):
        if m > 0:
            d = (today - timedelta(days=11 - i)).strftime("%Y-%m-%d")
            conn.execute("INSERT INTO study_sessions VALUES (?, 'subj_polity', ?, ?, ?, ?, ?)", (new_id("ses"), m, m * 2, max(2, m // 10), d, now))


# ── Engine 1: EchoMind Ebbinghaus Decay Twin (from Track 01) ──────────────────
def _days_since(iso: Optional[str]) -> float:
    if not iso:
        return 4.0
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return max(0.0, (datetime.now(timezone.utc) - dt).total_seconds() / 86400.0)
    except Exception:
        return 4.0


def compute_decay() -> dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT f.*, s.name AS subject_name, s.color FROM flashcards f JOIN subjects s ON s.id = f.subject_id"
        ).fetchall()
    cards = []
    stabs = []
    for r in rows:
        ease = max(1.3, float(r["ease"] or 2.5))
        iv = max(1.0, float(r["interval_days"] or 1.0))
        lap = int(r["lapses"] or 0)
        reps = int(r["repetitions"] or 0)
        S = max(0.9, (iv * (ease / 2.2) * (1 + reps * 0.25)) / (1 + lap * 0.45))
        stabs.append(S)
        t = _days_since(r["last_reviewed_at"] or r["created_at"])
        r_now = round(math.exp(-t / S) * 100, 1)
        r_7d = round(math.exp(-(t + 7.0) / S) * 100, 1)
        cards.append({
            **dict(r),
            "stability_days": round(S, 1),
            "recall_now_pct": r_now,
            "recall_7d_pct": r_7d,
            "risk": "critical" if r_7d < 45 else "watch" if r_7d < 72 else "strong",
        })
    cards.sort(key=lambda x: x["recall_7d_pct"])
    avg_s = sum(stabs) / len(stabs) if stabs else 3.5
    curve = [
        {"day": d, "skip_pct": round(math.exp(-d / avg_s) * 100, 1), "review_pct": round(math.exp(-d / (avg_s * 2.4)) * 100, 1)}
        for d in range(0, 31, 3)
    ]
    return {"avg_stability_days": round(avg_s, 1), "total_cards": len(cards), "cliff_cards": cards[:6], "all_cards": cards, "curve": curve}


# ── Engine 2: BKT Blindspot Radar (from Track 04) ─────────────────────────────
def compute_radar() -> dict[str, Any]:
    dims = ["recall", "speaking", "application", "speed", "transfer", "consistency"]
    with get_conn() as conn:
        scores: dict[str, list[int]] = {d: [] for d in dims}
        for r in conn.execute("SELECT dimension, score FROM practice_attempts").fetchall():
            d = str(r["dimension"]).lower()
            if d in scores:
                scores[d].append(int(r["score"]))
    axes = [{"label": d.title(), "key": d, "score": round(sum(scores[d]) / len(scores[d])) if scores[d] else 55} for d in dims]
    weakest = min(axes, key=lambda x: x["score"])
    strongest = max(axes, key=lambda x: x["score"])
    return {"axes": axes, "weakest": weakest, "strongest": strongest, "gap": strongest["score"] - weakest["score"]}


# ── Engine 3: Friction-Entropy Momentum Sequencer (from Track 05) ─────────────
def compute_sequence(energy: str = "medium") -> dict[str, Any]:
    emap = {"low": 1.0, "medium": 2.0, "high": 3.0}
    cap = emap.get(energy, 2.0)
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT t.*, s.name AS subject_name, s.color FROM tasks t LEFT JOIN subjects s ON s.id = t.subject_id WHERE t.status = 'open'"
        ).fetchall()
    seq = []
    for r in rows:
        est = max(5, int(r["estimate_min"] or 25))
        ereq = emap.get(str(r["energy"]), 2.0)
        friction = round((est / 30.0) * (1.0 + max(0.0, ereq - cap) * 0.55), 2)
        leverage = round(float(r["priority"] or 0.75), 2)
        m_score = round((leverage / max(0.25, math.sqrt(friction))) * 100.0, 1)
        seq.append({**dict(r), "friction": friction, "leverage": leverage, "momentum_score": m_score})
    seq.sort(key=lambda x: -x["momentum_score"])
    curve = []
    prob = 0.94
    mins = 0
    for i, item in enumerate(seq[:6], start=1):
        mins += item["estimate_min"]
        prob = max(0.32, round(prob * (0.97 - min(0.16, item["friction"] * 0.04)), 3))
        curve.append({"step": i, "minutes": mins, "completion_pct": round(prob * 100, 1)})
    return {"energy": energy, "sequence": seq, "curve": curve}


def get_battle_plan(energy: str = "medium") -> dict[str, Any]:
    decay = compute_decay()
    radar = compute_radar()
    seq = compute_sequence(energy)
    return {
        "decay": decay,
        "radar": radar,
        "momentum": seq,
        "sprint_recommendation": {
            "first_task": seq["sequence"][0] if seq["sequence"] else None,
            "cliff_card": decay["cliff_cards"][0] if decay["cliff_cards"] else None,
            "target_blindspot": radar["weakest"],
            "estimated_total_min": (seq["sequence"][0]["estimate_min"] if seq["sequence"] else 15) + 10,
        },
    }


def review_sm2(card_id: str, quality: int) -> dict[str, Any]:
    now = utc_now()
    with get_conn() as conn:
        r = conn.execute("SELECT * FROM flashcards WHERE id = ?", (card_id,)).fetchone()
        if not r:
            raise ValueError("Card not found")
        ease, iv, reps, lap = float(r["ease"]), int(r["interval_days"]), int(r["repetitions"]), int(r["lapses"])
        if quality < 3:
            reps, iv, lap = 0, 1, lap + 1
        else:
            iv = 1 if reps == 0 else 6 if reps == 1 else max(1, round(iv * ease))
            if quality == 3:
                iv = max(1, round(iv * 0.8))
            elif quality == 5:
                iv = max(iv + 1, round(iv * 1.3))
            reps += 1
        ease = max(1.3, round(ease + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)), 2))
        due = (datetime.now(timezone.utc) + timedelta(days=iv)).replace(microsecond=0).isoformat()
        conn.execute("UPDATE flashcards SET ease=?, interval_days=?, repetitions=?, lapses=?, due_at=?, last_reviewed_at=? WHERE id=?", (ease, iv, reps, lap, due, now, card_id))
        conn.execute("INSERT INTO study_sessions VALUES (?, ?, 2, ?, 1, ?, ?)", (new_id("ses"), r["subject_id"], 10 if quality >= 3 else 4, today_str(), now))
        return {"id": card_id, "ease": ease, "interval_days": iv, "repetitions": reps, "due_at": due}


def search_all(query: str, limit: int = 12) -> List[dict[str, Any]]:
    tokens = [t for t in re.sub(r"[^\w\s]", " ", query).split() if len(t) >= 2]
    if not tokens:
        return []
    fts_q = " OR ".join(f'"{t}"*' for t in tokens[:8])
    with get_conn() as conn:
        try:
            return [dict(r) for r in conn.execute(
                "SELECT kind, entity_id, subject_id, title, snippet(sankalp_fts, 4, '<b>', '</b>', '…', 20) AS snippet FROM sankalp_fts WHERE sankalp_fts MATCH ? ORDER BY bm25(sankalp_fts) LIMIT ?",
                (fts_q, limit),
            ).fetchall()]
        except sqlite3.OperationalError:
            return []


def get_overview() -> dict[str, Any]:
    with get_conn() as conn:
        subjects = [dict(r) for r in conn.execute("SELECT * FROM subjects ORDER BY weight_pct DESC").fetchall()]
        notes = [{**dict(r), "takeaways": json.loads(r["takeaways_json"] or "[]")} for r in conn.execute("SELECT n.*, s.name AS subject_name, s.color FROM notes n JOIN subjects s ON s.id = n.subject_id ORDER BY n.created_at DESC").fetchall()]
        xp = conn.execute("SELECT COALESCE(SUM(xp),0) FROM study_sessions").fetchone()[0]
        today_min = conn.execute("SELECT COALESCE(SUM(minutes),0) FROM study_sessions WHERE session_date = ?", (today_str(),)).fetchone()[0]
        days = {r["session_date"] for r in conn.execute("SELECT DISTINCT session_date FROM study_sessions WHERE minutes > 0").fetchall()}
        cur = datetime.now().date()
        if cur.strftime("%Y-%m-%d") not in days:
            cur -= timedelta(days=1)
        streak = 0
        while cur.strftime("%Y-%m-%d") in days:
            streak += 1
            cur -= timedelta(days=1)
    return {
        "subjects": subjects,
        "notes": notes,
        "kpis": {"xp": int(xp), "today_min": int(today_min), "streak_days": streak},
        "plan": get_battle_plan("medium"),
    }


def export_markdown() -> str:
    ov = get_overview()
    lines = ["# SankalpOS — Study & Mastery Export", "", f"XP: {ov['kpis']['xp']} · Streak: {ov['kpis']['streak_days']}d", "", "## Notes & Summaries", ""]
    for n in ov["notes"]:
        lines += [f"### {n['title']} ({n['subject_name']})", n["summary"], ""]
    lines += ["## Priority Momentum Queue", ""]
    for t in ov["plan"]["momentum"]["sequence"]:
        lines.append(f"- [ ] **{t['title']}** ({t['estimate_min']}m · score {t['momentum_score']})")
    return "\n".join(lines)
