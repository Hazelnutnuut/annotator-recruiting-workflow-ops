-- Per-annotator quality metrics for one delivery batch.
-- claims: one row per task an annotator claimed (from the task-claim system)
-- reviews: one row per QA review of a submitted task
--
-- output        = tasks submitted
-- pass_rate     = reviewed tasks that passed QA / reviewed tasks
-- rework_rate   = submitted tasks sent back for rework / submitted tasks
-- on_time_rate  = tasks submitted by their due date / submitted tasks

WITH submitted AS (
    SELECT * FROM claims
    WHERE batch = :batch AND submitted_at IS NOT NULL
),
reviewed AS (
    SELECT r.* FROM reviews r
    JOIN submitted s ON s.task_id = r.task_id
)
SELECT
    s.annotator_id,
    COUNT(*)                                                         AS output,
    ROUND(1.0 * (SELECT COUNT(*) FROM reviewed r
                 WHERE r.annotator_id = s.annotator_id AND r.result = 'pass')
          / NULLIF((SELECT COUNT(*) FROM reviewed r
                    WHERE r.annotator_id = s.annotator_id), 0), 3)    AS pass_rate,
    ROUND(1.0 * SUM(s.sent_back) / COUNT(*), 3)                      AS rework_rate,
    ROUND(1.0 * SUM(s.submitted_at <= s.due_at) / COUNT(*), 3)       AS on_time_rate
FROM submitted s
GROUP BY s.annotator_id
ORDER BY pass_rate ASC;
