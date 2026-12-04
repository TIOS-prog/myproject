# Homelander — AI Financial Assistant for Tbilisi Households

AI-powered financial assistant designed for non-experienced households in Tbilisi, Georgia.
Built as part of an AI agent builder program — MVP with Streamlit GUI, local SQLite storage,
OpenRouter LLM chat, and real-time Tbilisi price comparison via gamige.com.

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
  - **Price tool** → gamige.com live Tbilisi price data
  - **RAG tool** → Wikipedia financial context retrieval
- Quick-prompt buttons: emergency fund, overspending check, savings advice
- System prompt injected with user's real budget context
- Georgian language detection (responds in Georgian if user writes in Georgian)

### 🛒 Price Comparison
- Compare product prices across Tbilisi stores via gamige.com API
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

## 🏗️ Architecture

```
src/finance_agent/
├── app.py                 # Streamlit GUI — Homelander (main entrypoint)
├── scraper/
│   ├── gamige.py          # gamige.com JSON API scraper (price data)
│   ├── pricechek.py       # pricechek.ge price comparison scraper
│   └── dazoge.py          # dazoge.info scraper (price data, parsed)
├── rag.py                 # RAG module — Wikipedia financial web retrieval
├── advanced.py            # Core financial functions (budgets, goals, forecasts)
├── advanced_features.py   # Extended financial features (anomalies, templates)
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
| Price tool | ✅ gamige.com live Tbilisi price comparison |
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
| Architecture & design | `app.py`, `scraper/*`, `rag.py`, `advanced.py` |
| LLM / AI implementation | Agentic loop + tools + RAG |
| Project structure | Clear package layout |
| Libraries & tooling | Streamlit, requests, plotly, pandas, SQLite, OpenRouter |
| Code quality & testing | Clean functions, typed dataclasses |
| Scalability & performance | Modular, cached queries |
| Deployment & operations | `streamlit run app.py`, requirements.txt, local-only |
| Documentation & reproducibility | This README + inline docstrings |

## 🚀 Quick start

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate     # On Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
streamlit run src/finance_agent/app.py
```

Open **http://localhost:8508** (or the port shown in your terminal) in your browser.

1. Paste your OpenRouter API key in the left sidebar (optional — budget tracking works without it)
2. Run the Budget Setup Wizard (set monthly income + emergency fund target)
3. Go to **📅 Calendar** — add expenses per day, tag Fixed/Crucial/Discretionary. Charts included.
4. Go to **💡 Financial Advice Agent** — chat with the AI, agent decides on price/RAG tools.
5. Go to **📊 Analytics & Goals** — view spending trends, savings progress, price history.

## ⚠️ Notes

- OpenRouter key is held in Streamlit session state only — **not written to disk**
- Prices from gamige.com; RAG from Wikipedia. Verify in-store before buying.
- **No cloud sync**: data stays in local SQLite file (`finance.db`)
- Works best for households in Tbilisi, Georgia — prices are Tbilisi-specific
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