"""Shared Sarvam AI Indian-Language Router (/api/indic/*) — Standalone drop-in."""

from __future__ import annotations

import os
import re
from typing import Any, Optional

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sarvamai import SarvamAI

router = APIRouter(prefix="/api/indic", tags=["indian-languages"])

INDIC_LANGS: dict[str, dict[str, str]] = {
    "hi-IN": {"name": "Hindi", "native": "हिन्दी", "speaker": "priya"},
    "mr-IN": {"name": "Marathi", "native": "मराठी", "speaker": "soham"},
    "ta-IN": {"name": "Tamil", "native": "தமிழ்", "speaker": "kavitha"},
    "te-IN": {"name": "Telugu", "native": "తెలుగు", "speaker": "pooja"},
    "bn-IN": {"name": "Bengali", "native": "বাংলা", "speaker": "shubh"},
    "kn-IN": {"name": "Kannada", "native": "ಕನ್ನಡ", "speaker": "roopa"},
    "gu-IN": {"name": "Gujarati", "native": "ગુજરાતી", "speaker": "pooja"},
    "ml-IN": {"name": "Malayalam", "native": "മലയാളം", "speaker": "mani"},
    "pa-IN": {"name": "Punjabi", "native": "ਪੰਜਾਬੀ", "speaker": "anand"},
    "od-IN": {"name": "Odia", "native": "ଓଡ଼ିଆ", "speaker": "priya"},
    "en-IN": {"name": "English (India)", "native": "English", "speaker": "shubh"},
}


def _key() -> Optional[str]:
    return os.environ.get("SARVAM_API_KEY", "").strip() or None


def _client() -> SarvamAI:
    k = _key()
    if not k:
        raise RuntimeError("SARVAM_API_KEY is not configured.")
    return SarvamAI(api_subscription_key=k)


def _clean_err(exc: Exception) -> str:
    m = str(exc) or exc.__class__.__name__
    k = _key()
    if k and k in m:
        m = m.replace(k, "[REDACTED]")
    return re.sub(r"sk_[A-Za-z0-9_]{8,}", "[REDACTED]", m)[:220]


class TranslateReq(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)
    target_language_code: str = "hi-IN"
    source_language_code: str = "auto"
    mode: str = "modern-colloquial"


class TranslitReq(BaseModel):
    text: str = Field(..., min_length=1, max_length=1000)
    target_language_code: str = "hi-IN"
    source_language_code: str = "auto"


class DetectReq(BaseModel):
    text: str = Field(..., min_length=2, max_length=1000)


class SpeakReq(BaseModel):
    text: str = Field(..., min_length=1, max_length=1200)
    language_code: str = "hi-IN"
    speaker: Optional[str] = None


@router.get("/languages")
def list_languages() -> dict[str, Any]:
    return {"languages": INDIC_LANGS, "count": len(INDIC_LANGS)}


@router.post("/translate")
def translate_text(p: TranslateReq):
    if p.target_language_code not in INDIC_LANGS:
        return JSONResponse(status_code=400, content={"error": "Unsupported target language."})
    if not _key():
        return JSONResponse(status_code=503, content={"error": "SARVAM_API_KEY not configured."})
    try:
        resp = _client().text.translate(
            input=p.text[:1800],
            source_language_code=p.source_language_code,
            target_language_code=p.target_language_code,
            model="mayura:v1",
            mode=p.mode if p.mode in ("formal", "modern-colloquial", "classic-colloquial", "code-mixed") else "modern-colloquial",
        )
        return {
            "translated_text": str(getattr(resp, "translated_text", "") or "").strip(),
            "source_language_code": str(getattr(resp, "source_language_code", p.source_language_code) or ""),
            "target_language_code": p.target_language_code,
            "target_native": INDIC_LANGS[p.target_language_code]["native"],
            "model": "mayura:v1",
        }
    except Exception as exc:
        return JSONResponse(status_code=502, content={"error": "Translation failed.", "detail": _clean_err(exc)})


@router.post("/transliterate")
def transliterate_text(p: TranslitReq):
    if p.target_language_code not in INDIC_LANGS:
        return JSONResponse(status_code=400, content={"error": "Unsupported target language."})
    if not _key():
        return JSONResponse(status_code=503, content={"error": "SARVAM_API_KEY not configured."})
    try:
        resp = _client().text.transliterate(
            input=p.text[:900],
            source_language_code=p.source_language_code,
            target_language_code=p.target_language_code,
        )
        return {
            "transliterated_text": str(getattr(resp, "transliterated_text", "") or "").strip(),
            "target_language_code": p.target_language_code,
            "target_native": INDIC_LANGS[p.target_language_code]["native"],
        }
    except Exception as exc:
        return JSONResponse(status_code=502, content={"error": "Transliteration failed.", "detail": _clean_err(exc)})


@router.post("/detect")
def detect_language(p: DetectReq):
    if not _key():
        return JSONResponse(status_code=503, content={"error": "SARVAM_API_KEY not configured."})
    try:
        resp = _client().text.identify_language(input=p.text[:800])
        code = str(getattr(resp, "language_code", "") or "en-IN")
        meta = INDIC_LANGS.get(code, {"name": code, "native": code})
        return {"language_code": code, "name": meta["name"], "native": meta["native"]}
    except Exception as exc:
        return JSONResponse(status_code=502, content={"error": "Detection failed.", "detail": _clean_err(exc)})


@router.post("/speak")
def speak_indic(p: SpeakReq):
    if p.language_code not in INDIC_LANGS:
        return JSONResponse(status_code=400, content={"error": "Unsupported language."})
    if not _key():
        return JSONResponse(status_code=503, content={"error": "SARVAM_API_KEY not configured."})
    spk = p.speaker or INDIC_LANGS[p.language_code]["speaker"]
    try:
        resp = _client().text_to_speech.convert(
            text=p.text.strip()[:1200],
            language_code=p.language_code,
            speaker=spk,
            model="bulbul:v3",
            output_audio_codec="wav",
        )
        b64 = (getattr(resp, "audios", None) or [None])[0]
        if not b64:
            raise RuntimeError("No audio returned.")
        return {"audio_base64": b64, "language_code": p.language_code, "speaker": spk, "model": "bulbul:v3"}
    except Exception as exc:
        return JSONResponse(status_code=502, content={"error": "Speech synthesis failed.", "detail": _clean_err(exc)})
