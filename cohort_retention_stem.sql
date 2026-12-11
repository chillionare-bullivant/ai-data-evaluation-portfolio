WITH params AS (
    SELECT DATE '2026-12-07' AS cutoff_date
),
first_signup AS (
    SELECT
        ua.user_id,
        DATE_TRUNC('week', MIN(ua.event_time))::DATE AS cohort_week
    FROM user_activity ua
    CROSS JOIN params p
    WHERE ua.event_type = 'signup'
      AND ua.event_time::DATE <= p.cutoff_date
    GROUP BY ua.user_id
),
cohort_sizes AS (
    SELECT
        cohort_week,
        COUNT(*) AS cohort_size
    FROM first_signup
    GROUP BY cohort_week
),
period_spine AS (
    SELECT generate_series(0, 4) AS week_num
),
cohort_period_grid AS (
    SELECT
        cs.cohort_week,
        cs.cohort_size,
        ps.week_num,
        (cs.cohort_week + (ps.week_num * 7)) AS period_start_date,
        (cs.cohort_week + ((ps.week_num + 1) * 7) - 1) AS period_end_date
    FROM cohort_sizes cs
    CROSS JOIN period_spine ps
),
weekly_active AS (
    SELECT DISTINCT
        ua.user_id,
        DATE_TRUNC('week', ua.event_time)::DATE AS activity_week
    FROM user_activity ua
    CROSS JOIN params p
    WHERE ua.event_time::DATE <= p.cutoff_date
),
retained_counts AS (
    SELECT
        fs.cohort_week,
        ((wa.activity_week - fs.cohort_week) / 7) AS week_num,
        COUNT(DISTINCT fs.user_id) AS retained_users
    FROM first_signup fs
    JOIN weekly_active wa
        ON fs.user_id = wa.user_id
       AND wa.activity_week >= fs.cohort_week
    WHERE ((wa.activity_week - fs.cohort_week) / 7) BETWEEN 0 AND 4
    GROUP BY
        fs.cohort_week,
        ((wa.activity_week - fs.cohort_week) / 7)
)
SELECT
    cpg.cohort_week,
    cpg.week_num,
    cpg.cohort_size,
    CASE
        WHEN p.cutoff_date < cpg.period_end_date THEN NULL
        ELSE COALESCE(rc.retained_users, 0)
    END AS retained_users,
    CASE
        WHEN p.cutoff_date < cpg.period_end_date THEN NULL::NUMERIC
        ELSE COALESCE(rc.retained_users, 0)::NUMERIC / NULLIF(cpg.cohort_size, 0)
    END AS retention_rate,
    (p.cutoff_date < cpg.period_end_date) AS is_right_censored
FROM cohort_period_grid cpg
CROSS JOIN params p
LEFT JOIN retained_counts rc
    ON cpg.cohort_week = rc.cohort_week
   AND cpg.week_num = rc.week_num
ORDER BY
    cpg.cohort_week,
    cpg.week_num;
