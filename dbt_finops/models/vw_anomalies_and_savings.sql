SELECT
    'anomaly' AS record_type,
    COUNT(*) AS item_count
FROM cost_anomalies
UNION ALL
SELECT
    'optimization_recommendation' AS record_type,
    COUNT(*) AS item_count
FROM optimization_recommendations