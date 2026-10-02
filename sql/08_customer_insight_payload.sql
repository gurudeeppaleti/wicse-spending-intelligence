-- ============================================================
-- Complete Customer Monthly Insight Payload
-- WHAT + WHY + EVIDENCE
-- ============================================================

CREATE OR REPLACE FUNCTION get_customer_monthly_insight(
    p_customer_id TEXT,
    p_month DATE
)
RETURNS JSONB
LANGUAGE sql
STABLE
AS $$

SELECT jsonb_build_object(

    'customer_id', i.customer_id,

    'month', i.month,

    'summary',
        jsonb_build_object(
            'customer_segment', i.customer_segment,
            'previous_month_spend', i.previous_month_spend,
            'current_month_spend', i.current_month_spend,
            'change_usd', i.change_usd,
            'change_pct', i.change_pct,
            'monthly_target', i.monthly_target,
            'target_used_pct', i.target_used_pct,
            'remaining_to_target', i.remaining_to_target
        ),

    'top_category_increases',

        COALESCE(
            (
                SELECT jsonb_agg(
                    jsonb_build_object(
                        'category', x.merchant_category,
                        'previous_month_spend', x.previous_month_spend,
                        'current_month_spend', x.current_month_spend,
                        'change_usd', x.change_usd
                    )
                    ORDER BY x.change_usd DESC
                )

                FROM (
                    SELECT
                        merchant_category,
                        previous_month_spend,
                        current_month_spend,
                        change_usd

                    FROM customer_monthly_category_change

                    WHERE customer_id = p_customer_id
                      AND month = p_month
                      AND change_usd > 0

                    ORDER BY change_usd DESC

                    LIMIT 5
                ) x
            ),
            '[]'::jsonb
        ),

    'top_category_decreases',

        COALESCE(
            (
                SELECT jsonb_agg(
                    jsonb_build_object(
                        'category', x.merchant_category,
                        'previous_month_spend', x.previous_month_spend,
                        'current_month_spend', x.current_month_spend,
                        'change_usd', x.change_usd
                    )
                    ORDER BY x.change_usd
                )

                FROM (
                    SELECT
                        merchant_category,
                        previous_month_spend,
                        current_month_spend,
                        change_usd

                    FROM customer_monthly_category_change

                    WHERE customer_id = p_customer_id
                      AND month = p_month
                      AND change_usd < 0

                    ORDER BY change_usd

                    LIMIT 5
                ) x
            ),
            '[]'::jsonb
        ),

    'largest_transactions',

        COALESCE(
            (
                SELECT jsonb_agg(
                    jsonb_build_object(
                        'transaction_id', x.transaction_id,
                        'timestamp', x.transaction_timestamp,
                        'merchant', x.merchant_name,
                        'category', x.merchant_category,
                        'amount_usd', x.amount_usd,
                        'channel', x.channel
                    )
                    ORDER BY x.amount_usd DESC
                )

                FROM (
                    SELECT
                        transaction_id,
                        transaction_timestamp,
                        merchant_name,
                        merchant_category,
                        amount_usd,
                        channel

                    FROM customer_transaction_details

                    WHERE customer_id = p_customer_id
                      AND month = p_month
                      AND transaction_type = 'purchase'

                    ORDER BY amount_usd DESC

                    LIMIT 10
                ) x
            ),
            '[]'::jsonb
        )

)

FROM customer_monthly_insight i

WHERE i.customer_id = p_customer_id
  AND i.month = p_month;

$$;
