-- Cost per output minute per episode: V1 vs latest runtime, against a $/min benchmark.
-- Dialect: PostgreSQL. Synthetic Demo Data — recreated for portfolio demonstration.

WITH params AS (SELECT 100.0::numeric AS benchmark_per_min)   -- dummy benchmark
SELECT e.episode_id,
       s.show_title,
       e.artist,
       e.v1_duration_min,
       e.latest_duration_min,
       ROUND(e.latest_duration_min - e.v1_duration_min, 2)               AS runtime_change_min,
       e.total_cost_usd,
       ROUND(e.total_cost_usd / NULLIF(e.latest_duration_min, 0), 2)     AS cost_per_min,
       CASE
           WHEN e.latest_duration_min IS NULL THEN 'runtime missing'
           WHEN e.total_cost_usd / e.latest_duration_min > p.benchmark_per_min THEN 'over benchmark'
           ELSE 'within benchmark'
       END                                                               AS benchmark_status
FROM demo.episodes e
JOIN demo.shows s ON s.show_id = e.show_id
CROSS JOIN params p
ORDER BY cost_per_min DESC NULLS LAST;

-- Show-level roll-up: weight by minutes, not by episode count.
SELECT s.show_title,
       COUNT(*)                                                           AS episodes,
       ROUND(SUM(e.total_cost_usd) FILTER (WHERE e.latest_duration_min IS NOT NULL)
             / NULLIF(SUM(e.latest_duration_min), 0), 2)                  AS cost_per_min,
       COUNT(*) FILTER (WHERE e.latest_duration_min IS NULL)              AS missing_runtime
FROM demo.episodes e
JOIN demo.shows s ON s.show_id = e.show_id
GROUP BY s.show_title
ORDER BY cost_per_min DESC NULLS LAST;
