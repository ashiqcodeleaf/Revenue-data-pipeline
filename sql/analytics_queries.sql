-- ============================================================================
-- Revenue Analytics — Analytical Queries
-- Run these against the revenue_warehouse database after ETL load.
-- ============================================================================


-- ┌──────────────────────────────────────────────────────────────────────────┐
-- │ 1. MONTHLY REVENUE TREND                                                │
-- └──────────────────────────────────────────────────────────────────────────┘
SELECT
    DATE_TRUNC('month', invoice_date)::DATE AS month,
    COUNT(DISTINCT invoice_no)              AS total_orders,
    COUNT(*)                                AS total_items_sold,
    ROUND(SUM(total_amount)::NUMERIC, 2)    AS total_revenue,
    ROUND(AVG(total_amount)::NUMERIC, 2)    AS avg_order_value
FROM fact_transactions
GROUP BY DATE_TRUNC('month', invoice_date)
ORDER BY month;


-- ┌──────────────────────────────────────────────────────────────────────────┐
-- │ 2. TOP 10 PRODUCTS BY REVENUE                                           │
-- └──────────────────────────────────────────────────────────────────────────┘
SELECT
    ft.stock_code,
    dp.description,
    SUM(ft.quantity)                         AS total_quantity_sold,
    ROUND(SUM(ft.total_amount)::NUMERIC, 2)  AS total_revenue,
    COUNT(DISTINCT ft.invoice_no)            AS num_orders
FROM fact_transactions ft
JOIN dim_products dp ON ft.stock_code = dp.stock_code
GROUP BY ft.stock_code, dp.description
ORDER BY total_revenue DESC
LIMIT 10;


-- ┌──────────────────────────────────────────────────────────────────────────┐
-- │ 3. REVENUE BY COUNTRY                                                   │
-- └──────────────────────────────────────────────────────────────────────────┘
SELECT
    country,
    COUNT(DISTINCT invoice_no)               AS total_orders,
    COUNT(DISTINCT customer_id)              AS unique_customers,
    ROUND(SUM(total_amount)::NUMERIC, 2)     AS total_revenue,
    ROUND(AVG(total_amount)::NUMERIC, 2)     AS avg_item_value
FROM fact_transactions
WHERE customer_id != -1
GROUP BY country
ORDER BY total_revenue DESC;


-- ┌──────────────────────────────────────────────────────────────────────────┐
-- │ 4. CUSTOMER LIFETIME VALUE (TOP 20)                                     │
-- └──────────────────────────────────────────────────────────────────────────┘
SELECT
    ft.customer_id,
    dc.country,
    COUNT(DISTINCT ft.invoice_no)            AS total_orders,
    ROUND(SUM(ft.total_amount)::NUMERIC, 2)  AS lifetime_value,
    MIN(ft.invoice_date)                     AS first_purchase,
    MAX(ft.invoice_date)                     AS last_purchase,
    EXTRACT(DAY FROM MAX(ft.invoice_date) - MIN(ft.invoice_date)) AS days_active
FROM fact_transactions ft
JOIN dim_customers dc ON ft.customer_id = dc.customer_id
WHERE ft.customer_id != -1
GROUP BY ft.customer_id, dc.country
ORDER BY lifetime_value DESC
LIMIT 20;


-- ┌──────────────────────────────────────────────────────────────────────────┐
-- │ 5. DAILY REVENUE WITH MOVING AVERAGE (7-DAY)                            │
-- └──────────────────────────────────────────────────────────────────────────┘
SELECT
    invoice_date::DATE                              AS day,
    ROUND(SUM(total_amount)::NUMERIC, 2)            AS daily_revenue,
    ROUND(AVG(SUM(total_amount)) OVER (
        ORDER BY invoice_date::DATE
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    )::NUMERIC, 2)                                  AS moving_avg_7d
FROM fact_transactions
GROUP BY invoice_date::DATE
ORDER BY day;


-- ┌──────────────────────────────────────────────────────────────────────────┐
-- │ 6. REVENUE BY DAY OF WEEK                                               │
-- └──────────────────────────────────────────────────────────────────────────┘
SELECT
    dd.day_of_week,
    COUNT(DISTINCT ft.invoice_no)             AS total_orders,
    ROUND(SUM(ft.total_amount)::NUMERIC, 2)   AS total_revenue,
    ROUND(AVG(ft.total_amount)::NUMERIC, 2)   AS avg_item_value
FROM fact_transactions ft
JOIN dim_date dd ON ft.invoice_date::DATE = dd.date
GROUP BY dd.day_of_week
ORDER BY total_revenue DESC;


-- ┌──────────────────────────────────────────────────────────────────────────┐
-- │ 7. HOURLY SALES DISTRIBUTION                                            │
-- └──────────────────────────────────────────────────────────────────────────┘
SELECT
    EXTRACT(HOUR FROM invoice_date)::INT     AS hour_of_day,
    COUNT(*)                                 AS total_items,
    ROUND(SUM(total_amount)::NUMERIC, 2)     AS total_revenue
FROM fact_transactions
GROUP BY EXTRACT(HOUR FROM invoice_date)
ORDER BY hour_of_day;


-- ┌──────────────────────────────────────────────────────────────────────────┐
-- │ 8. CUSTOMER COHORT ANALYSIS (Monthly)                                   │
-- └──────────────────────────────────────────────────────────────────────────┘
WITH first_purchase AS (
    SELECT
        customer_id,
        DATE_TRUNC('month', MIN(invoice_date))::DATE AS cohort_month
    FROM fact_transactions
    WHERE customer_id != -1
    GROUP BY customer_id
),
monthly_activity AS (
    SELECT
        ft.customer_id,
        DATE_TRUNC('month', ft.invoice_date)::DATE AS activity_month
    FROM fact_transactions ft
    WHERE ft.customer_id != -1
    GROUP BY ft.customer_id, DATE_TRUNC('month', ft.invoice_date)
)
SELECT
    fp.cohort_month,
    ma.activity_month,
    (EXTRACT(YEAR FROM ma.activity_month) - EXTRACT(YEAR FROM fp.cohort_month)) * 12
        + (EXTRACT(MONTH FROM ma.activity_month) - EXTRACT(MONTH FROM fp.cohort_month))
        AS months_since_first,
    COUNT(DISTINCT ma.customer_id)           AS active_customers
FROM monthly_activity ma
JOIN first_purchase fp ON ma.customer_id = fp.customer_id
GROUP BY fp.cohort_month, ma.activity_month
ORDER BY fp.cohort_month, ma.activity_month;


-- ┌──────────────────────────────────────────────────────────────────────────┐
-- │ 9. PRODUCT BASKET ANALYSIS (Frequently bought together)                 │
-- └──────────────────────────────────────────────────────────────────────────┘
SELECT
    a.stock_code AS product_a,
    b.stock_code AS product_b,
    COUNT(*)     AS times_bought_together
FROM fact_transactions a
JOIN fact_transactions b
    ON a.invoice_no = b.invoice_no
    AND a.stock_code < b.stock_code
GROUP BY a.stock_code, b.stock_code
HAVING COUNT(*) >= 20
ORDER BY times_bought_together DESC
LIMIT 20;


-- ┌──────────────────────────────────────────────────────────────────────────┐
-- │ 10. MONTH-OVER-MONTH REVENUE GROWTH                                     │
-- └──────────────────────────────────────────────────────────────────────────┘
WITH monthly AS (
    SELECT
        DATE_TRUNC('month', invoice_date)::DATE      AS month,
        ROUND(SUM(total_amount)::NUMERIC, 2)         AS revenue
    FROM fact_transactions
    GROUP BY DATE_TRUNC('month', invoice_date)
)
SELECT
    month,
    revenue,
    LAG(revenue) OVER (ORDER BY month)               AS prev_month_revenue,
    ROUND(
        (revenue - LAG(revenue) OVER (ORDER BY month))
        / NULLIF(LAG(revenue) OVER (ORDER BY month), 0) * 100
    , 2)                                             AS mom_growth_pct
FROM monthly
ORDER BY month;
