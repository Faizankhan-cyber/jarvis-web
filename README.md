# J.A.R.V.I.S. — Personal AI Web Assistant

A sleek, Stark-inspired personal AI web assistant powered by **FastAPI**, **OpenRouter**, and **DuckDuckGo live web grounding**, built for serverless deployment on **Vercel**.

- **Live App (Vercel):** https://jarvis-web-001.vercel.app

---

## Features

- **Conversational AI Backend** — Stateless FastAPI serverless API (`/api/chat`, `/api/health`) integrated with OpenRouter (`openrouter/free` with automatic fallback models).
- **Live Web Grounding** — Automatically detects time-sensitive or explicit search queries (`latest`, `news`, `weather`, `search ...`) and grounds answers with verified DuckDuckGo (`ddgs`) search results and source citations.
- **Stark-Style Web HUD** — Interactive single-page interface in `public/index.html` with built-in local commands (calculator, notes, to-dos, reminders, quick website launcher, and voice/chat controls).
- **Graceful Offline Fallback** — Even without an API key configured, local tools and live DuckDuckGo web search continue to work cleanly.

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the J.A.R.V.I.S. Web HUD (`public/index.html`) |
| `GET` | `/api/health` | Returns backend status, AI provider/model, and web search availability |
| `POST` | `/api/chat` | Processes chat messages with optional conversation history and DuckDuckGo web grounding |

---

## Environment Variables

| Variable | Required | Default | Description |
| :--- | :--- | :--- | :--- |
| `OPENROUTER_API_KEY` | Yes (for AI replies) | — | Your OpenRouter API key |
| `OPENROUTER_MODEL` | No | `openrouter/free` | Preferred OpenRouter model ID |

> Never commit your `.env` file or API keys to GitHub. Configure `OPENROUTER_API_KEY` in **Vercel Dashboard → Project Settings → Environment Variables**.

---

## Run Locally

```bash
git clone https://github.com/Faizankhan-cyber/jarvis-web.git
cd jarvis-web
pip install -r requirements.txt
pip install uvicorn
```

Create a `.env` file in the project root:
```env
OPENROUTER_API_KEY=your_openrouter_key_here
OPENROUTER_MODEL=openrouter/free
```

Start the local server:
```bash
uvicorn api.index:app --reload --port 8000
```
Then open `http://localhost:8000` in your browser.

---

## Project Structure

```text
jarvis-web/
├── api/
│   └── index.py          # FastAPI serverless backend (OpenRouter + DuckDuckGo)
├── public/
│   └── index.html        # Stark HUD frontend
├── requirements.txt      # Python dependencies
├── vercel.json           # Vercel deployment configuration
└── README.md
```
