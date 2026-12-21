-- Cost split by show and cost bucket, with the top model's share of each bucket.
-- Dialect: PostgreSQL. Tables mirror data/*.csv (schema "demo").
-- Synthetic Demo Data — recreated for portfolio demonstration.

WITH canon AS (                                   -- fold legacy duplicate show IDs into the live one
    SELECT show_id, canonical_show_id, show_title
    FROM demo.shows
),
gen AS (
    SELECT c.canonical_show_id AS show_id,
           g.bucket,
           g.model,
           g.cost_usd
    FROM demo.generations g
    JOIN canon c ON c.show_id = g.show_id
),
bucket_totals AS (
    SELECT show_id, bucket, SUM(cost_usd) AS bucket_cost
    FROM gen
    GROUP BY show_id, bucket
),
model_rank AS (
    SELECT show_id, bucket, model,
           SUM(cost_usd) AS model_cost,
           ROW_NUMBER() OVER (PARTITION BY show_id, bucket ORDER BY SUM(cost_usd) DESC) AS rn
    FROM gen
    GROUP BY show_id, bucket, model
)
SELECT s.show_title,
       b.bucket,
       ROUND(b.bucket_cost, 2)                                                        AS bucket_cost_usd,
       ROUND(100.0 * b.bucket_cost / SUM(b.bucket_cost) OVER (PARTITION BY b.show_id), 1) AS pct_of_show,
       m.model                                                                        AS top_model,
       ROUND(100.0 * m.model_cost / b.bucket_cost, 1)                                 AS top_model_pct
FROM bucket_totals b
JOIN model_rank m ON m.show_id = b.show_id AND m.bucket = b.bucket AND m.rn = 1
JOIN demo.shows s ON s.show_id = b.show_id
ORDER BY s.show_title, b.bucket_cost DESC;
