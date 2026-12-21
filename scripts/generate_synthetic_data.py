"""
Generate the synthetic dataset behind the AI Chat -> Cost RCA dashboard.

Synthetic Demo Data — recreated for portfolio demonstration.
Every show, episode, artist, chat line, model name and dollar figure here is
invented. Nothing is copied from, or derived from, any real company's data.

Usage:
    python scripts/generate_synthetic_data.py            # default seed 42
    python scripts/generate_synthetic_data.py --seed 7   # a different universe

Writes to ./data:
    shows.csv, episodes.csv, generations.csv, regen_labels.csv,
    credit_ledger.csv, sync_log.csv, chat_threads.json, health_checks.json,
    data.js  (everything the dashboard needs, so index.html works offline)
"""
import argparse
import csv
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data"

LABEL = "Synthetic Demo Data — recreated for portfolio demonstration."
BENCHMARK_PER_MIN = 100.0          # dummy $ per output minute target
AS_OF = datetime(2026, 12, 15, 9, 0)

BUCKETS = ["Video", "LLM/Agent", "Image", "Audio", "Lip-sync", "Other"]
BUCKET_SHARE = [0.55, 0.12, 0.14, 0.06, 0.09, 0.04]
MODELS = {
    "Video": ["Video Model A", "Video Model B", "Video Model C"],
    "LLM/Agent": ["Text Agent X", "Text Agent Y"],
    "Image": ["Image Model P", "Image Model Q", "Image Model R"],
    "Audio": ["Voice Model V"],
    "Lip-sync": ["Sync Model L"],
    "Other": ["Upscaler U", "Misc Tool"],
}
MODEL_WEIGHT = {  # a few models carry most spend, as in real studios
    "Video": [0.72, 0.2, 0.08], "LLM/Agent": [0.8, 0.2],
    "Image": [0.6, 0.3, 0.1], "Audio": [1], "Lip-sync": [1], "Other": [0.7, 0.3],
}

SHOW_TITLES = [
    "Midnight Ledger", "Glass Orchard", "The Ninth Lantern", "Saltwater Vows",
    "Paper Crowns", "Echo Valley High", "Neon Monsoon", "The Quiet Heir",
    "Second Sunrise", "Iron Lotus",
]
GENRES = ["Romance", "Thriller", "Fantasy", "Drama", "Mystery"]
ARTISTS = [f"Artist {c}" for c in "ABCDEFGHIJKLMNOP"]
CHARS = ["Mira", "Kabir", "Ana", "Theo", "Lena", "Arjun", "Zoe", "Ravi"]

RCA_LABELS = ["ai_defect", "creative_change", "needed", "unknown"]
RCA_PROBS = [0.42, 0.30, 0.18, 0.10]

PROMPTS = {
    "ai_defect": [
        ("Shot {s}: {c}'s hand has six fingers again, please regenerate.", "hand"),
        ("Face drifts between frames in shot {s}, {c} looks like a different person.", "face"),
        ("Lip-sync is off by half a second in shot {s}.", "sync"),
        ("Background flickers in shot {s}, regenerate with the same prompt.", "flicker"),
    ],
    "creative_change": [
        ("Director wants shot {s} at night instead of dusk.", "night"),
        ("Make {c} angrier in shot {s}, she should slam the door.", "angrier"),
        ("Change {c}'s outfit to the red jacket for continuity with ep {e}.", "outfit"),
        ("Swap to a low-angle shot for {c}'s entrance in shot {s}.", "angle"),
    ],
    "needed": [
        ("Shot {s} is a new insert the script added, generating fresh.", "insert"),
        ("Extending shot {s} by two seconds to fit the voice-over.", "extend"),
        ("Need an alternate take of shot {s} for the trailer cut.", "trailer"),
    ],
    "unknown": [
        ("Regenerating shot {s}.", ""),
        ("Trying shot {s} again.", ""),
        ("One more of shot {s} please.", ""),
    ],
}
REPLIES = [
    "Queued {n} new generations for shot {s}.",
    "Done. {n} takes ready for review in shot {s}.",
    "Regenerated shot {s} with the updated prompt ({n} takes).",
]

# The naive keyword rule the dashboard compares against human labels.
KEYWORDS = {
    "ai_defect": ["fingers", "drift", "flicker", "off by", "glitch", "different person"],
    "creative_change": ["director", "wants", "change", "swap", "make", "angrier"],
    "needed": ["new insert", "extend", "alternate", "fresh"],
}


def keyword_guess(text: str) -> str:
    t = text.lower()
    for label in ["needed", "ai_defect", "creative_change"]:
        if any(k in t for k in KEYWORDS[label]):
            return label
    return "unknown"


def main(seed: int) -> None:
    rnd = random.Random(seed)
    OUT.mkdir(exist_ok=True)

    # ---- shows (two duplicate IDs simulate merged-show double counting) ----
    shows = []
    for i, title in enumerate(SHOW_TITLES):
        shows.append({
            "show_id": f"SHW-{1001 + i}", "show_title": title,
            "genre": rnd.choice(GENRES), "canonical_show_id": f"SHW-{1001 + i}",
        })
    for dup_of in ["SHW-1003", "SHW-1007"]:
        base = next(s for s in shows if s["show_id"] == dup_of)
        shows.append({**base, "show_id": f"{dup_of}-OLD", "canonical_show_id": dup_of})

    canonical = [s for s in shows if s["show_id"] == s["canonical_show_id"]]

    episodes, generations, regens, chats = [], [], [], {}
    gen_id = 1
    for s in canonical:
        n_eps = rnd.randint(9, 15)
        heavy = rnd.random() < 0.35           # some shows are simply costlier
        for e in range(1, n_eps + 1):
            ep_id = f"{s['show_id']}-E{e:02d}"
            artist = rnd.choice(ARTISTS)
            v1 = round(rnd.uniform(1.1, 2.4), 2)                    # minutes
            latest = round(max(0.8, v1 * rnd.uniform(0.85, 1.12)), 2)
            target_spend = latest * BENCHMARK_PER_MIN * rnd.uniform(0.62, 1.12) * (1.2 if heavy else 1)
            day = AS_OF - timedelta(days=rnd.randint(1, 45))
            if (AS_OF - day).days <= 2:
                latest = None   # runtime tracker is stale, so the newest episodes have no final runtime yet

            # regenerations + chat thread
            n_regen = min(9, int(rnd.expovariate(1 / 2.6)))
            thread, ep_regens = [], []
            t = day.replace(hour=10)
            for r in range(n_regen):
                label = rnd.choices(RCA_LABELS, RCA_PROBS)[0]
                # Artists phrase requests loosely: often the wording
                # sounds like a different cause than the one a reviewer assigns.
                phrased_as = label if rnd.random() < 0.58 else rnd.choice([l for l in RCA_LABELS if l != label])
                tmpl, _ = rnd.choice(PROMPTS[phrased_as])
                shot = rnd.randint(1, 24)
                text = tmpl.format(s=shot, c=rnd.choice(CHARS), e=max(1, e - 1))
                takes = rnd.randint(2, 6)
                t += timedelta(minutes=rnd.randint(8, 70))
                thread.append({"ts": t.strftime("%Y-%m-%d %H:%M"), "role": "artist", "who": artist, "text": text})
                t += timedelta(minutes=rnd.randint(1, 6))
                thread.append({"ts": t.strftime("%Y-%m-%d %H:%M"), "role": "agent", "who": "Studio Agent",
                               "text": rnd.choice(REPLIES).format(n=takes, s=shot)})
                ep_regens.append({
                    "regen_id": f"{ep_id}-R{r + 1}", "episode_id": ep_id, "shot": shot,
                    "prompt_text": text, "takes": takes, "human_label": label,
                    "keyword_label": keyword_guess(text),
                })
            regens += ep_regens
            chats[ep_id] = thread

            # generations: split spend across buckets and models
            noise = [max(0.01, w * rnd.uniform(0.75, 1.3)) for w in BUCKET_SHARE]
            tot = sum(noise)
            bucket_cost = {}
            for b, w in zip(BUCKETS, noise):
                spend = target_spend * w / tot
                n_calls = max(1, int(spend / rnd.uniform(1.5, 6)))
                remaining = spend
                for k in range(n_calls):
                    c = remaining if k == n_calls - 1 else round(spend / n_calls * rnd.uniform(0.6, 1.4), 2)
                    c = round(max(0.05, min(c, remaining)), 2)
                    remaining -= c
                    generations.append({
                        "generation_id": gen_id, "episode_id": ep_id, "show_id": s["show_id"],
                        "bucket": b, "model": rnd.choices(MODELS[b], MODEL_WEIGHT[b])[0],
                        "cost_usd": c,
                        "is_regeneration": int(b in ("Video", "Image", "Lip-sync") and rnd.random() < min(0.6, n_regen / 10)),
                        "created_at": (day + timedelta(minutes=rnd.randint(0, 600))).strftime("%Y-%m-%d %H:%M"),
                    })
                    gen_id += 1
                bucket_cost[b] = round(sum(g["cost_usd"] for g in generations if g["episode_id"] == ep_id and g["bucket"] == b), 2)
            spend = round(sum(bucket_cost.values()), 2)
            episodes.append({
                "episode_id": ep_id, "show_id": s["show_id"], "episode_no": e, "artist": artist,
                "v1_duration_min": v1, "latest_duration_min": latest,
                "total_cost_usd": spend, **{f"cost_{b.lower().replace('/', '_').replace('-', '_')}": v for b, v in bucket_cost.items()},
                "regenerations": n_regen, "produced_on": day.strftime("%Y-%m-%d"),
            })

    # a handful of generations booked under the old duplicate show IDs
    for g in rnd.sample(generations, 40):
        if g["show_id"] in ("SHW-1003", "SHW-1007"):
            g["show_id"] = g["show_id"] + "-OLD"

    # ---- credit ledger: billed total is a bit higher than attributed (unattributed gap) ----
    attributed = sum(g["cost_usd"] for g in generations)
    gap_share = rnd.uniform(0.03, 0.05)
    ledger = []
    by_day = {}
    for g in generations:
        d = g["created_at"][:10]
        by_day[d] = by_day.get(d, 0) + g["cost_usd"]
    for d in sorted(by_day):
        ledger.append({"ledger_date": d, "billed_usd": round(by_day[d] * (1 + gap_share * rnd.uniform(0.6, 1.4)), 2)})
    billed = sum(r["billed_usd"] for r in ledger)

    # ---- sync log: one source is stale ----
    sync = [
        {"source": "generations_db", "last_synced": (AS_OF - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M"), "sla_hours": 6},
        {"source": "chat_export", "last_synced": (AS_OF - timedelta(hours=5)).strftime("%Y-%m-%d %H:%M"), "sla_hours": 6},
        {"source": "runtime_tracker", "last_synced": (AS_OF - timedelta(hours=31)).strftime("%Y-%m-%d %H:%M"), "sla_hours": 24},
        {"source": "credit_ledger", "last_synced": (AS_OF - timedelta(hours=8)).strftime("%Y-%m-%d %H:%M"), "sla_hours": 24},
    ]

    # ---- health checks computed from the data above ----
    gen_eps = {g["episode_id"] for g in generations}
    ep_ids = {e["episode_id"] for e in episodes}
    ep_sum = round(sum(e["total_cost_usd"] for e in episodes), 2)
    missing_runtime = [e["episode_id"] for e in episodes if e["latest_duration_min"] is None]
    dup_ids = [s["show_id"] for s in shows if s["show_id"] != s["canonical_show_id"]]
    dup_rows = sum(1 for g in generations if g["show_id"] in dup_ids)
    stale = []
    for r in sync:
        age = (AS_OF - datetime.strptime(r["last_synced"], "%Y-%m-%d %H:%M")).total_seconds() / 3600
        r["age_hours"] = round(age, 1)
        if age > r["sla_hours"]:
            stale.append(r["source"])
    labelled = [r for r in regens]
    agree = sum(1 for r in labelled if r["human_label"] == r["keyword_label"])
    heuristic_acc = round(100 * agree / len(labelled), 1) if labelled else 0

    checks = [
        {"check": "Source freshness within SLA", "status": "warn" if stale else "pass",
         "detail": f"{len(stale)} of {len(sync)} sources stale: {', '.join(stale)}" if stale else "All sources inside SLA"},
        {"check": "Every episode has generations", "status": "pass" if ep_ids <= gen_eps else "warn",
         "detail": f"{len(ep_ids & gen_eps)} of {len(ep_ids)} episodes matched"},
        {"check": "Episode totals = sum of generations", "status": "pass" if abs(ep_sum - attributed) < 1 else "warn",
         "detail": f"${ep_sum:,.2f} vs ${attributed:,.2f}"},
        {"check": "Billed credits = attributed spend", "status": "warn" if billed - attributed > 0.01 * billed else "pass",
         "detail": f"{100 * (billed - attributed) / billed:.1f}% of billed spend unattributed (${billed - attributed:,.0f})"},
        {"check": "No duplicate show IDs", "status": "warn" if dup_ids else "pass",
         "detail": f"{len(dup_ids)} legacy IDs map to live shows; {dup_rows} generation rows booked under them"},
        {"check": "Final runtime present", "status": "warn" if missing_runtime else "pass",
         "detail": f"{len(missing_runtime)} recent episodes missing latest runtime (stale runtime tracker)" if missing_runtime else "All episodes have a runtime"},
        {"check": "No negative or zero costs", "status": "pass" if all(g["cost_usd"] > 0 for g in generations) else "warn",
         "detail": f"{len(generations):,} generation rows checked"},
        {"check": "Regeneration labels complete", "status": "pass",
         "detail": f"{len(labelled)} regenerations human-labelled"},
    ]

    # ---- write files ----
    def write_csv(name, rows):
        with open(OUT / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

    write_csv("shows.csv", shows)
    write_csv("episodes.csv", episodes)
    write_csv("generations.csv", generations)
    write_csv("regen_labels.csv", regens)
    write_csv("credit_ledger.csv", ledger)
    write_csv("sync_log.csv", sync)
    (OUT / "chat_threads.json").write_text(json.dumps(chats, indent=1), encoding="utf-8")
    meta = {"label": LABEL, "as_of": AS_OF.strftime("%Y-%m-%d %H:%M"), "benchmark_per_min": BENCHMARK_PER_MIN,
            "seed": seed, "heuristic_accuracy_pct": heuristic_acc,
            "billed_usd": round(billed, 2), "attributed_usd": round(attributed, 2)}
    (OUT / "health_checks.json").write_text(json.dumps({"meta": meta, "checks": checks, "sync": sync}, indent=1), encoding="utf-8")

    # model share per bucket for the dashboard
    model_spend = {}
    for g in generations:
        key = (g["bucket"], g["model"])
        model_spend[key] = model_spend.get(key, 0) + g["cost_usd"]
    models = [{"bucket": b, "model": m, "cost": round(v, 2)} for (b, m), v in sorted(model_spend.items())]

    bundle = {
        "meta": meta, "buckets": BUCKETS,
        "shows": [{"id": s["show_id"], "title": s["show_title"], "genre": s["genre"]} for s in canonical],
        "episodes": episodes, "regens": regens, "chats": chats,
        "checks": checks, "sync": sync, "models": models,
    }
    (OUT / "data.js").write_text(
        f"// {LABEL}\n// Generated by scripts/generate_synthetic_data.py (seed {seed}). Do not edit by hand.\n"
        f"window.DEMO_DATA = {json.dumps(bundle, separators=(',', ':'))};\n",
        encoding="utf-8",
    )
    print(f"{len(canonical)} shows, {len(episodes)} episodes, {len(generations):,} generations, "
          f"{len(regens)} regenerations, keyword heuristic agrees with humans {heuristic_acc}% of the time")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    main(ap.parse_args().seed)
