# AI Chat → Cost RCA Dashboard

> **Synthetic Demo Data — recreated for portfolio demonstration.**
> All shows, artists, models, chat lines and dollar figures are invented. No employer code, data or names are used.

**Live demo:** https://connectankitpatel1999-ap.github.io/ai-chat-cost-rca-dashboard/

An interactive dashboard that turns an AI video studio's chat logs and generation records into cost insight. It answers three questions a production lead asks every week:

1. **Where does the money go?** Cost split by bucket and model, and cost per output minute against a benchmark.
2. **Why do episodes get regenerated?** Root causes of regeneration requests, labelled by a human reviewer.
3. **Can we trust these numbers?** Automated freshness and reconciliation checks, shown next to the figures they protect.

---

## Problem

In an AI video studio, artists ask an agent for shots in a chat, and every generation costs credits. Spend is spread across six cost buckets: Video, LLM/Agent, Image, Audio, Lip-sync and Other. Production also runs against a **cost per output minute** target (set to a dummy **$100/min** here).

Three things make the raw numbers misleading:

- **Regenerations hide in chat.** The reason a shot was redone ("six fingers again", "director wants night") lives only in the chat text.
- **Sources drift apart.** The billing ledger, the generation log and the runtime tracker sync on different schedules, so totals don't always match.
- **IDs get merged.** When shows are renamed or merged, old IDs keep collecting spend and inflate per-show totals.

## Architecture

```
 chat export ──┐
 generations ──┼─► generate_synthetic_data.py ─► data/*.csv  ─► sql/*.sql   (analysis + checks in Postgres)
 runtime log ──┤                                 data/data.js ─► index.html (static dashboard, no backend)
 credit ledger ┘
```

| Layer | What it does |
|---|---|
| `scripts/generate_synthetic_data.py` | Builds 10 fake shows, about 120 episodes, about 5,800 generation rows, regeneration requests with chat threads, a credit ledger and a sync log. It plants realistic problems: an unattributed billing gap, legacy duplicate show IDs, and a stale runtime source |
| `sql/` | PostgreSQL logic for the same views: cost split, $/min vs benchmark, RCA roll-up and confusion matrix, data-health checks |
| `index.html` · `app.js` · `styles.css` | Plain HTML/JS dashboard. One row of KPI cards, then separate panels: cost split, RCA, a sortable paginated episode table, chat drill-down, data health |
| `data/data.js` | The same data as one JS object, so the dashboard opens with a double-click (browsers block `fetch()` of local CSVs) |

## Key insights (from the synthetic data, seed 42)

- **Video is about 55% of spend**, and one video model takes about 73% of video spend. Model choice is the biggest lever on cost.
- **Average cost per minute sits right at the $100 benchmark, but 57 of 112 timed episodes are over it.** The average hides a long tail, so the episode table sorts by $/min to surface it.
- **AI defects are the largest regeneration cause (about 42%)**, ahead of creative changes (about 27%). Defect-driven regenerations are the cost to push back on with model or prompt fixes. Creative changes are a production-planning conversation.
- **A keyword rule agreed with human reviewers only about 58% of the time**, so it was dropped in favour of human labels (see below).

### Why human labels instead of a keyword heuristic

The first version labelled regenerations by keywords: "fingers" or "flicker" meant an AI defect, and "director" or "change" meant a creative change. When checked against a reviewer's labels it agreed on only about 58% of requests. Artists word things loosely: "make her angrier" can be covering for a model that ignored the prompt, and "one more please" carries no reason at all. A label that is wrong 4 times in 10 would send cost conversations to the wrong team. So every regeneration now gets a reviewer label, and `sql/regen_rca_rollup.sql` keeps the confusion matrix so the rule can be re-tested later.

## Data quality checks

Shown in the dashboard's **Data health & reconciliation** panel and reproducible with `sql/data_health_checks.sql`:

| Check | Result on demo data | Why it matters |
|---|---|---|
| Source freshness inside SLA | ⚠ runtime tracker stale | Stale runtime means missing $/min for the newest episodes |
| Every episode has generations | ✓ | Catches broken joins |
| Episode totals = sum of generations | ✓ | Roll-ups must tie back to rows |
| Billed credits = attributed spend | ⚠ about 3% unattributed | Credits billed but not linked to any episode |
| No duplicate show IDs | ⚠ 2 legacy IDs still booking spend | Merged shows double-count unless folded |
| Final runtime present | ⚠ 8 recent episodes | Same root cause as the stale source |
| No zero or negative costs | ✓ | Sanity guard |
| Regeneration labels complete | ✓ | RCA percentages need full coverage |

The dashboard is built so that a warning sits next to the numbers it affects, not hidden in a separate report.

## How to run locally

```bash
git clone https://github.com/connectankitpatel1999-ap/ai-chat-cost-rca-dashboard.git
cd ai-chat-cost-rca-dashboard

# 1) open the dashboard: just double-click index.html, or
python -m http.server 8000          # then visit http://localhost:8000

# 2) (optional) make a fresh synthetic dataset; standard library only
python scripts/generate_synthetic_data.py --seed 7
```

### Run the SQL in PostgreSQL (optional)

```sql
CREATE SCHEMA demo;
-- create tables matching the CSV headers, then for example:
\copy demo.episodes FROM 'data/episodes.csv' CSV HEADER NULL ''
```

Then run any file in `sql/`. Every query was tested against PostgreSQL 16 with the bundled data.

## Repo layout

```
├── index.html  styles.css  app.js
├── data/       shows.csv  episodes.csv  generations.csv  regen_labels.csv
│               credit_ledger.csv  sync_log.csv  chat_threads.json  health_checks.json  data.js
├── scripts/    generate_synthetic_data.py
├── sql/        cost_by_bucket.sql  duration_vs_benchmark.sql  regen_rca_rollup.sql  data_health_checks.sql
└── README.md   LICENSE
```

## GitHub Pages

Go to **Settings → Pages**, choose *Deploy from a branch → main → / (root)*, and the dashboard goes live at the link at the top.

---

Built by **Ankit Patel**, Data Analyst / Analytics Engineer · [Portfolio](https://connectankitpatel1999-ap.github.io) · [LinkedIn](https://linkedin.com/in/ankit-patel-ap99)
