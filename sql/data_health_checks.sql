-- Automated data-health and reconciliation checks. Each query returns one row:
-- check_name, status ('pass' | 'warn'), detail. UNION them into a scheduled job.
-- Dialect: PostgreSQL. Synthetic Demo Data — recreated for portfolio demonstration.

-- 1) Freshness: every source synced inside its SLA
SELECT 'source_freshness' AS check_name,
       CASE WHEN COUNT(*) FILTER (WHERE age_h > sla_hours) = 0 THEN 'pass' ELSE 'warn' END AS status,
       COUNT(*) FILTER (WHERE age_h > sla_hours) || ' of ' || COUNT(*) || ' sources stale: '
         || COALESCE(STRING_AGG(source, ', ') FILTER (WHERE age_h > sla_hours), '-') AS detail
FROM (
    SELECT source, sla_hours,
           EXTRACT(EPOCH FROM (TIMESTAMP '2026-12-15 09:00' - last_synced)) / 3600 AS age_h
    FROM demo.sync_log
) t

UNION ALL
-- 2) Episode totals reconcile with generation rows
SELECT 'episode_totals_match_generations',
       CASE WHEN ABS(e.total - g.total) < 1 THEN 'pass' ELSE 'warn' END,
       'episodes $' || ROUND(e.total, 2) || ' vs generations $' || ROUND(g.total, 2)
FROM (SELECT SUM(total_cost_usd) AS total FROM demo.episodes) e,
     (SELECT SUM(cost_usd)       AS total FROM demo.generations) g

UNION ALL
-- 3) Billed credits vs attributed spend (the "unattributed gap")
SELECT 'billed_vs_attributed',
       CASE WHEN (l.billed - g.attributed) / l.billed > 0.01 THEN 'warn' ELSE 'pass' END,
       ROUND(100 * (l.billed - g.attributed) / l.billed, 1) || '% of billed spend unattributed'
FROM (SELECT SUM(billed_usd) AS billed     FROM demo.credit_ledger) l,
     (SELECT SUM(cost_usd)   AS attributed FROM demo.generations)   g

UNION ALL
-- 4) Spend booked under legacy duplicate show IDs (inflates per-show totals if not folded)
SELECT 'duplicate_show_ids',
       CASE WHEN COUNT(*) = 0 THEN 'pass' ELSE 'warn' END,
       COUNT(*) || ' generation rows under legacy show IDs'
FROM demo.generations g
JOIN demo.shows s ON s.show_id = g.show_id
WHERE s.show_id <> s.canonical_show_id

UNION ALL
-- 5) Final runtime present
SELECT 'final_runtime_present',
       CASE WHEN COUNT(*) = 0 THEN 'pass' ELSE 'warn' END,
       COUNT(*) || ' episodes missing latest runtime'
FROM demo.episodes
WHERE latest_duration_min IS NULL

UNION ALL
-- 6) No zero or negative costs
SELECT 'no_non_positive_costs',
       CASE WHEN COUNT(*) = 0 THEN 'pass' ELSE 'warn' END,
       COUNT(*) || ' rows with cost <= 0'
FROM demo.generations
WHERE cost_usd <= 0;
