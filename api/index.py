#!/usr/bin/env python3
"""
J.A.R.V.I.S. Web Backend — FastAPI Serverless API for Vercel
Stateless, lightweight, supports OpenRouter (free tier) + DuckDuckGo live web grounding.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

try:
    from dotenv import load_dotenv

    # Load local .env (in jarvis-web/ or parent workspace) for local development
    _base = Path(__file__).resolve().parent.parent
    load_dotenv(_base / ".env")
    load_dotenv(_base.parent / ".env")
except Exception:
    pass

try:
    import requests
except Exception:
    requests = None  # type: ignore

try:
    from ddgs import DDGS

    DDGS_AVAILABLE = True
except Exception:
    DDGS = None  # type: ignore
    DDGS_AVAILABLE = False

OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_OPENROUTER_MODEL = os.environ.get("OPENROUTER_MODEL", "openrouter/free").strip() or "openrouter/free"

SYSTEM_PROMPT = (
    "You are J.A.R.V.I.S., a polished, intelligent, friendly personal AI assistant. "
    "Explain science, technology, programming, and general topics clearly in simple, natural language "
    "without unnecessary repetition. Be concise unless the user asks for depth. "
    "Never pretend to have searched the internet unless verified search results are provided in the prompt. "
    "Return only your final helpful response."
)

CURRENT_INFO_PATTERNS = [
    r"\blatest\b",
    r"\bcurrent\b",
    r"\brecent\b",
    r"\btoday\b",
    r"\bnews\b",
    r"\bhappening\b",
    r"\bdevelopments?\b",
    r"\bsearch\s+(?:for|about|the\s+web)?\b",
    r"\bfind\s+(?:current\s+)?info(?:rmation)?\b",
    r"\blook\s+up\b",
    r"\bweather\b",
    r"\bprice\s+of\b",
    r"\bscore\b",
    r"\bwho\s+won\b",
    r"\b202[5-9]\b",
    r"\bupdate(?:s)?\s+on\b",
    r"\btutorials?\b",
]

app = FastAPI(title="J.A.R.V.I.S. Web API", version="2.1")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    history: List[ChatMessage] = Field(default_factory=list)
    web_grounding: bool = True


def _needs_web_search(text: str) -> bool:
    low = text.lower()
    return any(re.search(pat, low) for pat in CURRENT_INFO_PATTERNS)


def _ddgs_search(query: str, max_results: int = 5) -> List[Dict[str, str]]:
    if not DDGS_AVAILABLE:
        return []
    results: List[Dict[str, str]] = []
    try:
        with DDGS() as ddgs:
            for item in ddgs.text(query, max_results=max_results):
                results.append(
                    {
                        "title": str(item.get("title") or "Source").strip(),
                        "snippet": str(item.get("body") or item.get("snippet") or "").strip(),
                        "url": str(item.get("href") or item.get("link") or "").strip(),
                    }
                )
    except Exception:
        return []
    return results


def _get_openrouter_key() -> str:
    return os.environ.get("OPENROUTER_API_KEY", "").strip()


@app.get("/")
def serve_index() -> Any:
    index_file = Path(__file__).resolve().parent.parent / "public" / "index.html"
    if index_file.exists():
        return FileResponse(index_file, media_type="text/html")
    return JSONResponse({"status": "J.A.R.V.I.S. API online"})


@app.get("/api/health")
def health() -> Dict[str, Any]:
    has_key = bool(_get_openrouter_key())
    return {
        "status": "online",
        "ai_connected": has_key,
        "provider": "OpenRouter" if has_key else "Offline",
        "model": DEFAULT_OPENROUTER_MODEL if has_key else "none",
        "web_search_available": DDGS_AVAILABLE,
    }


@app.post("/api/chat")
def chat(req: ChatRequest) -> Dict[str, Any]:
    user_text = req.message.strip()
    api_key = _get_openrouter_key()

    # Check if user explicitly asked for a web search
    explicit_search = re.match(
        r"^(?:search\s+(?:the\s+web\s+)?(?:for\s+)?|web\s+search\s+|google\s+)(.+)$",
        user_text,
        flags=re.IGNORECASE,
    )
    search_query = explicit_search.group(1).strip() if explicit_search else user_text
    wants_web = req.web_grounding and (bool(explicit_search) or _needs_web_search(user_text))

    web_items: List[Dict[str, str]] = []
    sources: List[Dict[str, str]] = []
    used_search = False

    if wants_web and DDGS_AVAILABLE:
        web_items = _ddgs_search(search_query, max_results=5)
        if web_items:
            used_search = True
            sources = [{"title": i["title"], "url": i["url"]} for i in web_items if i["url"]]

    # If no OpenRouter API key is configured, return DuckDuckGo results if searched, or setup guide
    if not api_key:
        if used_search:
            lines = [f'Live web search results for "{search_query}":\n']
            for idx, item in enumerate(web_items, 1):
                lines.append(f"{idx}. {item['title']}\n   {item['snippet']}")
            return {
                "reply": "\n".join(lines),
                "source_type": "web_ddgs",
                "provider": "DuckDuckGo",
                "model": "web-search",
                "sources": sources,
            }
        return {
            "reply": (
                "AI backend is not configured yet because `OPENROUTER_API_KEY` is not set.\n\n"
                "To enable AI on Vercel:\n"
                "1. Open your project in Vercel Dashboard → Settings → Environment Variables\n"
                "2. Add `OPENROUTER_API_KEY` with your OpenRouter key and redeploy.\n\n"
                "Local commands (calculator, notes, to-dos, reminders, open websites, and `search <topic>`) still work!"
            ),
            "source_type": "local",
            "provider": "Offline",
            "model": "none",
            "sources": [],
        }

    if requests is None:
        return {
            "reply": "Server is missing the `requests` package.",
            "source_type": "error",
            "provider": "Error",
            "model": "none",
            "sources": [],
        }

    # Build prompt with verified web context if a search was actually performed
    prompt_content = user_text
    if used_search:
        ctx = ["Verified live web search results (DuckDuckGo):"]
        for idx, item in enumerate(web_items, 1):
            ctx.append(f"[{idx}] {item['title']} — {item['snippet']} ({item['url']})")
        prompt_content = (
            f"{user_text}\n\n"
            + "\n".join(ctx)
            + "\n\nUse the verified web search results above to answer accurately and concisely."
        )

    messages: List[Dict[str, str]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    for h in req.history[-12:]:
        if h.role in ("user", "assistant") and h.content.strip():
            messages.append({"role": h.role, "content": h.content.strip()[:1500]})
    messages.append({"role": "user", "content": prompt_content})

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://jarvis-web.vercel.app",
        "X-Title": "J.A.R.V.I.S. Web Assistant",
    }

    candidates = ["openrouter/free"]
    for fb in (DEFAULT_OPENROUTER_MODEL, "meta-llama/llama-3.3-70b-instruct:free", "google/gemma-3-27b-it:free"):
        if fb and fb not in candidates:
            candidates.append(fb)

    last_err = ""
    for model_id in candidates:
        try:
            resp = requests.post(
                OPENROUTER_API_URL,
                headers=headers,
                json={"model": model_id, "messages": messages, "temperature": 0.7},
                timeout=22,
            )
            if resp.status_code in (401, 403):
                return {
                    "reply": "OpenRouter authentication failed. Please verify your `OPENROUTER_API_KEY` environment variable.",
                    "source_type": "error",
                    "provider": "OpenRouter",
                    "model": model_id,
                    "sources": [],
                }
            if resp.status_code in (404, 429, 502, 503):
                last_err = f"HTTP {resp.status_code}"
                continue
            resp.raise_for_status()
            data = resp.json()
            answer = (
                data.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
                or ""
            ).strip()
            answer = re.sub(r"<think>.*?</think>", "", answer, flags=re.DOTALL).strip()
            if not answer:
                last_err = "Empty model response"
                continue
            used_model = str(data.get("model") or model_id)
            return {
                "reply": answer,
                "source_type": "web_grounded" if used_search else "ai_general",
                "provider": "OpenRouter + DuckDuckGo" if used_search else "OpenRouter",
                "model": used_model,
                "sources": sources,
            }
        except Exception as exc:
            last_err = str(exc)

    return {
        "reply": f"OpenRouter is temporarily busy or unreachable ({last_err}). Please try again in a moment.",
        "source_type": "error",
        "provider": "OpenRouter",
        "model": DEFAULT_OPENROUTER_MODEL,
        "sources": sources,
    }
