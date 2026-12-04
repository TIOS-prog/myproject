# Homelander — AI Financial Assistant for Georgia Households

AI-powered financial assistant designed for non-experienced households across Georgia.
Built as part of an AI agent builder program — MVP with Streamlit GUI, local SQLite storage,
OpenRouter LLM chat, and real-time Georgia price comparison via gamige.com.

## ✨ Features

### 📅 Calendar (Tab 1)
- Monthly grid calendar tracking daily expenditure
- Add expenses manually per day with category + amount
- Tag each expense as 🔴 Fixed / 🟡 Crucial / 🟢 Discretionary
- View daily spending totals and monthly summary
- **Charts**: pie chart of expenses by type, line chart of monthly spending trend
- **Manage expenses**: edit / delete existing entries (inline)

### 💡 Financial Advice Agent (Tab 2)
- Chat-based advisor powered by OpenRouter free model
- **Agentic loop**: LLM decides whether to call tools based on user question
  - **Price tool** → gamige.com live Georgia price data
  - **Web search** → SearXNG fallback when local scrapers return nothing
  - **RAG tool** → Wikipedia financial context retrieval
- Quick-prompt buttons: emergency fund, overspending check, savings advice
- System prompt injected with user's real budget context
- Georgian language detection (responds in Georgian if user writes in Georgian)

### 🛒 Price Comparison
- Compare product prices across Georgia stores via gamige.com API
- Current prices + old prices + discount percentages
- Show cheapest and most expensive stores per product
- Track price history and detect significant drops

### ⚙️ Settings
- User preferences (budget, currency, language, theme, font)
- OpenRouter API key configuration (optional — features work without it)
- Bill processing method (OpenRouter AI Vision / Local OCR)
- Notifications and auto-categorization controls
- Budget alert thresholds per category

### 💰 Savings Goals
- Create savings goals with target amounts and deadlines
- Track monthly contributions
- Forecast months remaining to reach each goal
- Visual progress indicators

### 🛡️ Admin Panel (for multi-user hosting)
- Global settings: SearXNG URL, feature toggles (price search, cashback, RAG)
- Default currency and budget alert threshold for new users
- Reset all user data (admin only)
- Password-protected via `ADMIN_PASSWORD` environment variable

## 🏗️ Architecture

```
src/finance_agent/
├── app.py                 # Streamlit GUI — Homelander (main entrypoint)
├── scraper/
│   ├── gamige.py          # gamige.com JSON API scraper (price data)
│   ├── pricechek.py       # pricechek.ge price comparison scraper
│   └── dazoge.py          # dazoge.info scraper (price data, parsed)
├── searxng_search.py      # Web search via local SearXNG instance
├── rag.py                 # RAG module — Wikipedia financial web retrieval
├── advanced.py            # Core financial functions (budgets, goals, forecasts)
├── advanced_features.py   # Extended financial features (anomalies, templates)
├── admin.py               # Admin panel for multi-user hosting
├── cashback_db.py         # Cashback offer database
├── cashback_rag.py        # RAG tool for querying cashback offers
├── cashback_tracker.py    # Cashback tracking utilities
├── models/                # (reserved)
├── ui/                    # (reserved)
└── data/                  # SQLite DB created at runtime (finance.db)
```

### Agentic Loop Flow

```
User: "How much do eggs cost?" / "ბედანი რა ღირს?"
    ↓
LLM (routing) decides → Price tool? (YES/NO)
    ↓
If YES → gamige.com scraper → real price data
  ↳ If no results → SearXNG web search fallback
If NO → RAG → Wikipedia financial context
    ↓
LLM (main) answers grounded in real tool/RAG data + budget context
    ↓
User gets final answer
```

### LLM/AI Implementation Rubric Coverage

| Feature | Status |
|---|---|
| Agentic loop | ✅ LLM decides, calls tool, sees result, answers |
| Price tool | ✅ gamige.com live Georgia price comparison |
| Web search fallback | ✅ SearXNG when local scrapers return nothing |
| RAG tool | ✅ Wikipedia financial context retrieval |
| Budget context | ✅ LLM knows user's income/remaining budget |
| Language support | ✅ Georgian detection + Georgian responses |
| Price history tracking | ✅ Record and compare prices over time |
| Anomaly detection | ✅ Flag unusually high expenses |
| Savings goals | ✅ Create, track, forecast goals |
| Currency conversion | ✅ Approximate GEL/USD/EUR rates |
| Category budgets | ✅ Set and monitor per-category limits |
| CSV import/export | ✅ Move data in/out of SQLite |

### Rubric mapping

| Category | Where it's covered |
|---|---|
| Architecture & design | `app.py`, `scraper/*`, `rag.py`, `advanced.py`, `admin.py` |
| LLM / AI implementation | Agentic loop + tools + RAG |
| Project structure | Clear package layout |
| Libraries & tooling | Streamlit, requests, plotly, pandas, SQLite, OpenRouter |
| Code quality & testing | Clean functions, typed dataclasses |
| Scalability & performance | Modular, cached queries |
| Deployment & operations | `streamlit run app.py`, requirements.txt, local-only, Docker-ready |
| Documentation & reproducibility | This README + inline docstrings |

## 📋 Prerequisites

**You must have Python 3.9+ installed first.**

| OS | How to install Python |
|---|---|
| **Windows** | Download from [python.org](https://python.org/downloads/windows/) → check **"Add Python to PATH"** during install |
| **macOS** | `brew install python@3.11` or download from [python.org](https://python.org/downloads/macos/) |
| **Linux (Ubuntu/Debian)** | `sudo apt update && sudo apt install python3 python3-venv python3-pip` |
| **Linux (Fedora/RHEL)** | `sudo dnf install python3 python3-venv python3-pip` |
| **Linux (Arch)** | `sudo pacman -S python python-pip` |

Verify installation:
```bash
python3 --version   # or: python --version on Windows
# Should show Python 3.9.x or higher
```

---

## 🚀 Quick start

### 🐧 Linux / macOS
```bash
# Option 1: One-command launcher (recommended)
python3 install_and_run.py

# Option 2: Manual steps
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run src/finance_agent/app.py
```

### 🪟 Windows
```cmd
:: Option 1: Double-click launcher (easiest)
:: Just double-click `install_and_run.bat` in File Explorer

:: Option 2: Command Prompt
install_and_run.bat

:: Option 3: PowerShell (if .bat doesn't work)
.\install_and_run.ps1

:: Option 4: Manual steps
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run src\finance_agent\app.py
```

Open **http://localhost:8508** (or the port shown in your terminal) in your browser.

1. Paste your OpenRouter API key in the left sidebar (optional — budget tracking works without it)
2. Run the Budget Setup Wizard (set monthly income + emergency fund target)
3. Go to **📅 Calendar** — add expenses per day, tag Fixed/Crucial/Discretionary. Charts included.
4. Go to **💡 Financial Advice Agent** — chat with the AI, agent decides on price/RAG/web search tools.
5. Go to **📊 Analytics & Goals** — view spending trends, savings progress, price history.

### 🌐 Optional: Web Search (SearXNG)

If you want the agent to find products when local scrapers return nothing, run your own SearXNG instance:

```bash
docker run -d --name searxng -p 8080:8080 searxng/searxng:latest
```

Then in the Admin panel, set the SearXNG URL to `http://localhost:8080/search`.

### 🛡️ Optional: Admin Panel

To enable the admin panel, set an environment variable before launching:

```bash
export ADMIN_PASSWORD="your-secure-password"
streamlit run src/finance_agent/app.py
```

Then sign in as `admin` and click **Admin Panel** from the Settings page.

---

## ⚠️ Notes

- OpenRouter key is held in Streamlit session state only — **not written to disk**
- Prices from gamige.com; RAG from Wikipedia. Verify in-store before buying.
- **No cloud sync**: data stays in local SQLite file (`finance.db`)
- Works best for households across Georgia — prices are Georgia-specific
- Georgians can type in Georgian; the assistant will respond in Georgian automatically

## 🔮 Roadmap (post-MVP)

- Add more RAG sources (bank pages, news, government data)
- Add multi-currency support
- Add multi-user household support with role-based access
- Add more price comparison sources (carrefour.ge, afisha.ge, local chains)
- Add expense receipt OCR with bill image upload
- Add predictive spending forecasts
- Add bank transaction import

## 📦 Requirements

- Python 3.9+
- Streamlit >= 1.28.0
- requests >= 2.31.0
- beautifulsoup4 >= 4.12.0
- pandas (for dataframes and charts)
- plotly (for interactive visualizations)
- sqlite3 (built into Python — no install needed)

See `requirements.txt` for exact pinned versions.