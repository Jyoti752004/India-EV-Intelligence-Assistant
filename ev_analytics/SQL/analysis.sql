-- Q1: EV-to-charging-station ratio by state
-- Which states have the worst EV-to-charger ratio —
-- i.e., where is charging infrastructure lagging demand the most?
CREATE VIEW vw_ev_to_charger_ratio AS
WITH ev_totals AS(
    SELECT
        state,
        SUM(ev_count) AS total_ev_count
    FROM ev_state_yearly
    WHERE is_partial_year = false
    GROUP BY state
),
charger_total AS (
    SELECT
        state,
        MAX(cumulative_stations) AS total_stations
    FROM ev_charging_stations
    WHERE is_partial_year = false
    GROUP BY state
)
SELECT
    e.state,
    e.total_ev_count,
    c.total_stations,
    ROUND(e.total_ev_count::numeric / NULLIF(c.total_stations, 0), 1) AS evs_per_charger
FROM ev_totals e
JOIN charger_total c 
    USING(state)
ORDER BY evs_per_charger DESC;

-- Q2: Year-over-year EV growth rate by state
-- Which states are growing fastest/slowest in EV adoption, year by year?
CREATE VIEW vw_yoy_growth AS
WITH yearly AS(
    SELECT
        state,
        year,
        SUM(ev_count) AS total_ev_count
    FROM ev_state_yearly
    WHERE is_partial_year = false
    GROUP BY state, year
)
SELECT
    state,
    year,
    total_ev_count,
    LAG(total_ev_count) OVER (PARTITION BY state ORDER BY year) AS prev_yr_count,
    ROUND(
        100.0* (total_ev_count - LAG(total_ev_count) OVER (PARTITION BY state ORDER BY year)) 
        / NULLIF(LAG(total_ev_count) OVER (PARTITION BY state ORDER BY year), 0), 2
    ) AS yoy_growth_pct
FROM yearly
ORDER BY state, year;

-- Q3: Top 5 fastest-growing states (by YoY growth)
-- Using 2024 as the reference year — 2025/2026 excluded due to apparent registration-lag undercounting
CREATE VIEW vw_top5_growth_states AS
WITH yearly AS(
    SELECT
        state,
        year,
        SUM(ev_count) AS ev_count
    FROM ev_state_yearly
    WHERE is_partial_year = false
        AND year <= 2024
    GROUP BY state, year
),
growth AS (
    SELECT
        state,
        year,
        ev_count,
        LAG(ev_count) OVER (PARTITION BY state ORDER BY year) AS prev_year_count,
        100.0 * (ev_count - LAG(ev_count) OVER (PARTITION BY state ORDER BY year))
        / NULLIF(LAG(ev_count) OVER (PARTITION BY state ORDER BY year), 0) AS yoy_growth_pct
    FROM yearly
)
SELECT
    state,
    ev_count,
    prev_year_count,
    ROUND(yoy_growth_pct, 2) AS yoy_growth_pct,
    RANK() OVER (ORDER BY yoy_growth_pct DESC) AS growth_rank
FROM growth
WHERE year = 2024
    AND prev_year_count > 0 
ORDER BY growth_rank
LIMIT 5;

-- Q4: 2-Wheeler vs 4-Wheeler market share over time
-- How has the EV category mix shifted from 2020 to 2026?
-- Note: 2025/2026 figures are likely under-reported due to registration lag
CREATE VIEW vw_ev_category_market_share AS
WITH categorized AS (
    SELECT
        year,
        is_partial_year,
        Case 
            WHEN vehicle_category ILIKE '%TWO WHEELER%' THEN 'TWO_WHEELER'
            WHEN vehicle_category ILIKE '%THREE WHEELER%' THEN 'THREE_WHEELER'
            WHEN vehicle_category IN (
                'LIGHT MOTOR VEHICLE',
                'LIGHT PASSENGER VEHICLE',
                'FOUR WHEELER (Invalid Carriage)'
            ) THEN 'FOUR_WHEELER'
            ELSE 'OTHER'
        END AS vehicle_category,
        ev_count
    FROM ev_category_yearly
)
SELECT
    year,
    vehicle_category,
    SUM(ev_count) AS ev_count,
    ROUND(
        100.0 * SUM(ev_count) / SUM(SUM(ev_count)) OVER (PARTITION BY year), 2
    ) AS market_share_pct
FROM categorized
GROUP BY year, vehicle_category
ORDER BY year, vehicle_category;

-- Q5: National cumulative EV adoption trend
-- What does India's cumulative EV adoption curve look like, 2020-2026?
-- Note: 2025/2026 are likely under-reported due to registration lag
CREATE VIEW vw_national_cumulative_ev_adoption AS
WITH yearly AS (
    SELECT
        year,
        SUM(ev_count) AS ev_count
    FROM ev_state_yearly
    GROUP BY year
)
SELECT
    year,
    ev_count,
    SUM(ev_count) OVER (ORDER BY year) AS cumulative_ev_count,
    CASE WHEN year >= 2025 THEN true ELSE false END AS under_reported
FROM yearly
ORDER BY year;

-- Q6: 3-year rolling average of EV adoption per state
-- Smooths out year-to-year noise (including the 2025/26 reporting dip)
-- to show the underlying adoption trend per state.
CREATE VIEW vw_rolling_3yr_avg_ev_adoption AS
WITH yearly AS (
    SELECT
        state,
        year,
        SUM(ev_count) AS ev_count
    FROM ev_state_yearly
    GROUP BY state, year
)
SELECT
    state,
    year,
    ev_count,
    ROUND(
        AVG(ev_count) OVER (
            PARTITION BY state
            ORDER BY year
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ), 1
    ) AS rolling_3yr_avg
FROM yearly
ORDER BY state, year;

-- Q7: In which states is the charging-infrastructure 
-- gap widening fastest, not just large in absolute terms?
CREATE VIEW vw_gap_widening AS
WITH ev_yearly AS (
    SELECT state, year, SUM(ev_count) AS ev_count
    FROM ev_state_yearly
    WHERE is_partial_year = false AND year <= 2024
    GROUP BY state, year
),
charger_yearly AS (
    SELECT state, year, MAX(cumulative_stations) AS cumulative_stations
    FROM ev_charging_stations
    WHERE is_partial_year = false AND year <= 2024
    GROUP BY state, year
),
combined AS (
    SELECT
        e.state, e.year, e.ev_count, c.cumulative_stations,
        LAG(e.ev_count) OVER (PARTITION BY e.state ORDER BY e.year) AS prev_ev_count,
        LAG(c.cumulative_stations) OVER (PARTITION BY e.state ORDER BY e.year) AS prev_stations
    FROM ev_yearly e
    JOIN charger_yearly c ON e.state = c.state AND e.year = c.year
),
growth_compare AS (
    SELECT
        state, year, ev_count, cumulative_stations,
        ROUND(100.0 * (ev_count - prev_ev_count) / NULLIF(prev_ev_count, 0), 2) AS ev_growth_pct,
        ROUND(100.0 * (cumulative_stations - prev_stations) / NULLIF(prev_stations, 0), 2) AS charger_growth_pct
    FROM combined
    WHERE prev_ev_count > 0 AND prev_stations > 0
)
SELECT
    state, year, ev_count, cumulative_stations, ev_growth_pct, charger_growth_pct,
    ROUND(ev_growth_pct - charger_growth_pct, 2) AS gap_widening_score
FROM growth_compare
WHERE year = 2024;

