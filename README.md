# Wapas

Refund-recovery tools for Indian consumers. The long-term goal is an agent that takes a screenshot or email of a failed refund, builds the case, drafts the complaint to the company's legally required grievance officer, tracks the legal deadlines and escalates step by step until the money comes back. The user approves every message before it is sent.

**What exists today** is the first piece: a free rights checker. You pick what went wrong, enter the dates, and it shows the legal deadlines, the compensation owed and what to do next, each with the rule it comes from and the date that rule was last checked.

- No AI is involved. Every date, amount and citation comes from a fixed rules engine.
- No personal data is collected. The API takes only a category and dates, and rejects any other field.

This is general information, not legal advice. Check the official text before relying on it.

## What the checker covers

| Case | Rule used | Source |
|---|---|---|
| Online shopping complaint | The grievance officer must acknowledge within 48 hours and resolve within one month. Unchanged by the amendment in force from 1 Jan 2027. | Consumer Protection (E-Commerce) Rules, 2020, Rule 4(5) |
| UPI payment to a person, debited but not credited | Reversal by the next day (T+1), then ₹100 a day of delay | RBI circular DPSS.CO.PD No.629/02.01.014/2019-20 |
| UPI payment to a merchant, debited but not confirmed | Reversal within 5 days (T+5), then ₹100 a day of delay | Same RBI circular |
| After complaining to your bank | You can go to the RBI ombudsman after 30 days, or once the bank's reply leaves you unhappy. You then have 90 days to file. | RBI Integrated Ombudsman Scheme, 2026 |

Not covered yet: failed online card payments (the reversal deadline couldn't be confirmed from RBI's official text, so the checker gives no deadline or amount for it and says so) and airline refunds.

Each rule in `wapas/rules.py` records its official source and the date it was last checked against that source. Deadlines are computed in India time.

## Layout

| Path | What |
|---|---|
| `wapas/rules.py` | Rules engine: deadlines, compensation, ombudsman window |
| `wapas/api.py` | FastAPI service: `GET /health`, `POST /api/check` |
| `tests/` | Unit tests for the rules engine and the API |
| `frontend/` | Next.js 16 app: landing page and checker |
| `render.yaml` | Render Blueprint for the API |
| `requirements.txt` | Pinned Python dependencies |

## Setup

You need Python 3.12 and Node 24.

Backend, from the project root:

```
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux
pip install -r requirements.txt
```

Frontend:

```
cd frontend
npm install
```

Run `npm install` inside `frontend/`, not in the project root.

## Run

Start the API (port 8000):

```
python -m uvicorn wapas.api:app --port 8000
```

Start the frontend in a second terminal:

```
cd frontend
npm run dev
```

Open http://localhost:3000.

Try the API directly:

```
curl -X POST http://localhost:8000/api/check \
  -H "Content-Type: application/json" \
  -d '{"category": "upi_p2p", "transaction_date": "2026-12-10"}'
```

### Configuration

| Variable | Where | Default | Purpose |
|---|---|---|---|
| `NEXT_PUBLIC_API_URL` | frontend (see `frontend/.env.example`) | `http://localhost:8000` | Address of the API |
| `ALLOWED_ORIGINS` | API | `http://localhost:3000` | Comma-separated browser origins the API accepts |

## Tests

From the project root, with the Python environment active:

```
python -m unittest discover -s tests -t .
```

This runs the rules-engine tests (deadlines, month ends, time zones, compensation, ombudsman window) and the API tests (validation, no personal data accepted, responses built from the rules engine).

Frontend checks, inside `frontend/`:

```
npm run lint
npx tsc --noEmit
npm run build
```

## Deploy

- **API:** Render, New > Blueprint, using `render.yaml`. Set `ALLOWED_ORIGINS` to the frontend URL.
- **Frontend:** Vercel, root directory `frontend`. Set `NEXT_PUBLIC_API_URL` to the Render URL.

## Contributing a rule

Deadlines, legal citations and compensation amounts live only in `wapas/rules.py`. A rule goes in only after you've read it in an official source, and it must record that source and the date checked. If you can't verify a rule, list it in `UNVERIFIED` in that file instead of coding it.

## License

[MIT](LICENSE)
