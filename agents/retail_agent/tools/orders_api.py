from functools import lru_cache

from google.cloud import bigquery

from ..config import settings


@lru_cache(maxsize=1)
def _bq() -> bigquery.Client:
    return bigquery.Client(project=settings.google_cloud_project or None)


def get_orders(user_id: str, limit: int = 10) -> dict:
    """Row-level filtered order history. user_id MUST come from authenticated
    session, never from model output, to prevent IDOR.
    """
    query = f"""
        SELECT order_id, placed_at, status, total_cents, currency,
               ARRAY_AGG(STRUCT(sku, qty, unit_price_cents)) AS items
        FROM `{settings.google_cloud_project}.{settings.bq_dataset}.{settings.bq_orders_table}`
        WHERE user_id = @user_id
        GROUP BY order_id, placed_at, status, total_cents, currency
        ORDER BY placed_at DESC
        LIMIT @limit
    """
    job = _bq().query(
        query,
        job_config=bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("user_id", "STRING", user_id),
                bigquery.ScalarQueryParameter("limit", "INT64", limit),
            ]
        ),
    )
    return {"orders": [dict(r) for r in job.result()]}
