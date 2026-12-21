-- Regeneration root causes, and how often a keyword rule agrees with the human label.
-- Dialect: PostgreSQL. Synthetic Demo Data — recreated for portfolio demonstration.

-- 1) Root-cause mix per show (human labels are the source of truth)
SELECT s.show_title,
       r.human_label,
       COUNT(*)                                                                  AS regenerations,
       SUM(r.takes)                                                              AS extra_takes,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY s.show_title), 1) AS pct_of_show
FROM demo.regen_labels r
JOIN demo.episodes e ON e.episode_id = r.episode_id
JOIN demo.shows s    ON s.show_id = e.show_id
GROUP BY s.show_title, r.human_label
ORDER BY s.show_title, regenerations DESC;

-- 2) Confusion matrix: keyword rule vs human reviewer
SELECT human_label,
       COUNT(*) FILTER (WHERE keyword_label = 'ai_defect')       AS kw_ai_defect,
       COUNT(*) FILTER (WHERE keyword_label = 'creative_change') AS kw_creative_change,
       COUNT(*) FILTER (WHERE keyword_label = 'needed')          AS kw_needed,
       COUNT(*) FILTER (WHERE keyword_label = 'unknown')         AS kw_unknown,
       ROUND(100.0 * AVG((keyword_label = human_label)::int), 1) AS keyword_agreement_pct
FROM demo.regen_labels
GROUP BY human_label
ORDER BY human_label;
