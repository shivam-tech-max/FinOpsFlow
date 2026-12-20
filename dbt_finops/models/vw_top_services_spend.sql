SELECT
    ProviderName AS cloud_provider,
    ServiceCategory AS service_category,
    CustomerTier AS customer_tier,
    COUNT(*) AS usage_records,
    ROUND(SUM(EffectiveCost), 2) AS total_spend
FROM focus_billing
GROUP BY 1, 2, 3
ORDER BY total_spend DESC