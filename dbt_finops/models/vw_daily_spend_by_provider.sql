SELECT
    CAST(ChargePeriodStart AS DATE) AS billing_date,
    ProviderName AS cloud_provider,
    CustomerTier AS customer_tier,
    COUNT(*) AS record_count,
    ROUND(SUM(EffectiveCost), 2) AS total_effective_cost
FROM focus_billing
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3