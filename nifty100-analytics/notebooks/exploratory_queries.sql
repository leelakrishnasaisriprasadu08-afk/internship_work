-- Exploratory SQL Queries for Nifty 100 Analytics (D-04)
-- Database: data/nifty100.db (12 tables loaded from Production_Database)
-- All monetary values are in INR Crore.
-- Note: market_cap and stock_prices datasets are SIMULATED (is_simulated = 1).

-- 1. Row counts across core and supplementary tables
SELECT 'companies' AS table_name, COUNT(*) AS row_count FROM companies
UNION ALL SELECT 'sectors', COUNT(*) FROM sectors
UNION ALL SELECT 'peer_groups', COUNT(*) FROM peer_groups
UNION ALL SELECT 'profitandloss', COUNT(*) FROM profitandloss
UNION ALL SELECT 'balancesheet', COUNT(*) FROM balancesheet
UNION ALL SELECT 'cashflow', COUNT(*) FROM cashflow
UNION ALL SELECT 'analysis', COUNT(*) FROM analysis
UNION ALL SELECT 'prosandcons', COUNT(*) FROM prosandcons
UNION ALL SELECT 'documents', COUNT(*) FROM documents
UNION ALL SELECT 'financial_ratios', COUNT(*) FROM financial_ratios
UNION ALL SELECT 'market_cap (SIMULATED)', COUNT(*) FROM market_cap
UNION ALL SELECT 'stock_prices (SIMULATED)', COUNT(*) FROM stock_prices;

-- 2. Company count and total index weight by broad sector
SELECT
    s.broad_sector,
    COUNT(*) AS company_count,
    ROUND(SUM(s.index_weight_pct), 2) AS total_index_weight_pct
FROM sectors s
GROUP BY s.broad_sector
ORDER BY company_count DESC;

-- 3. Orphan company_ids in financial tables (present in P&L but absent from companies)
SELECT DISTINCT p.company_id
FROM profitandloss p
LEFT JOIN companies c ON UPPER(TRIM(c.company_id)) = UPPER(TRIM(p.company_id))
WHERE c.company_id IS NULL
ORDER BY p.company_id;

-- 4. Top 15 companies by Sales in 2024 (INR Crore)
SELECT
    c.company_id,
    c.company_name,
    s.broad_sector,
    p.year,
    p.sales,
    p.net_profit,
    p.opm_percentage
FROM profitandloss p
JOIN companies c ON UPPER(TRIM(c.company_id)) = UPPER(TRIM(p.company_id))
LEFT JOIN sectors s ON UPPER(TRIM(s.company_id)) = UPPER(TRIM(c.company_id))
WHERE p.year LIKE '%2024%'
ORDER BY p.sales DESC
LIMIT 15;

-- 5. Debt-free companies in latest period (Interest Expense = 0)
SELECT
    c.company_id,
    c.company_name,
    s.broad_sector,
    p.year,
    p.interest,
    CASE WHEN COALESCE(p.interest, 0) = 0 THEN 'Debt Free' ELSE CAST(p.interest AS TEXT) END AS interest_status
FROM profitandloss p
JOIN companies c ON UPPER(TRIM(c.company_id)) = UPPER(TRIM(p.company_id))
LEFT JOIN sectors s ON UPPER(TRIM(s.company_id)) = UPPER(TRIM(c.company_id))
WHERE p.year LIKE '%2024%'
  AND COALESCE(p.interest, 0) = 0
ORDER BY c.company_id;

-- 6. Top 15 companies by Operating Cash Flow in 2024 (INR Crore)
SELECT
    c.company_id,
    c.company_name,
    s.broad_sector,
    cf.year,
    cf.operating_activity,
    cf.investing_activity,
    cf.financing_activity,
    cf.net_cash_flow
FROM cashflow cf
JOIN companies c ON UPPER(TRIM(c.company_id)) = UPPER(TRIM(cf.company_id))
LEFT JOIN sectors s ON UPPER(TRIM(s.company_id)) = UPPER(TRIM(c.company_id))
WHERE cf.year LIKE '%2024%' OR cf.year LIKE '%-24'
ORDER BY cf.operating_activity DESC
LIMIT 15;

-- 7. Financial ratios summary by sector (excluding Financials for avg D/E comparison)
SELECT
    s.broad_sector,
    COUNT(DISTINCT fr.company_id) AS companies,
    ROUND(AVG(fr.return_on_equity_pct), 2) AS avg_roe_pct,
    ROUND(AVG(fr.net_profit_margin_pct), 2) AS avg_npm_pct,
    CASE
        WHEN s.broad_sector = 'Financials' THEN 'SKIPPED (Financials)'
        ELSE CAST(ROUND(AVG(fr.debt_to_equity), 2) AS TEXT)
    END AS avg_debt_to_equity
FROM financial_ratios fr
JOIN sectors s ON UPPER(TRIM(s.company_id)) = UPPER(TRIM(fr.company_id))
WHERE fr.year LIKE '%2024%'
GROUP BY s.broad_sector
ORDER BY avg_roe_pct DESC;

-- 8. Simulated valuation dataset sanity check (SIMULATED)
SELECT
    'SIMULATED' AS data_source_label,
    COUNT(DISTINCT company_id) AS companies,
    MIN(year) AS min_year,
    MAX(year) AS max_year,
    ROUND(AVG(pe_ratio), 2) AS avg_pe_ratio,
    ROUND(AVG(pb_ratio), 2) AS avg_pb_ratio
FROM market_cap;

-- 9. Peer groups breakdown
SELECT peer_group_name, COUNT(*) AS member_count, SUM(is_benchmark) AS benchmarks
FROM peer_groups
GROUP BY peer_group_name
ORDER BY member_count DESC;
