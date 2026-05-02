import os

import httpx

TOOLS_URL = os.environ.get("TOOLS_SERVER_URL", "http://localhost:8080")


def query_telemetry(asset: str, metric: str, window_minutes: int = 60) -> dict:
    """Returns recent samples for an asset/metric pair.

    In prod this hits BigQuery time-series tables fed from Pub/Sub. The mock
    server returns deterministic synthetic data keyed off (asset, metric).
    """
    r = httpx.get(
        f"{TOOLS_URL}/telemetry",
        params={"asset": asset, "metric": metric, "window_minutes": window_minutes},
        timeout=5.0,
    )
    r.raise_for_status()
    return r.json()


def detect_anomaly(samples: list[dict], threshold_stddev: float = 2.0) -> dict:
    """Flag telemetry samples that are far from the mean.

    `samples` should contain items with a numeric `value` field, like the
    response from `query_telemetry`.
    """
    values = [float(sample["value"]) for sample in samples if "value" in sample]
    if not values:
        return {"count": 0, "mean": None, "stddev": None, "anomalies": []}

    mean = sum(values) / len(values)
    variance = sum((value - mean) ** 2 for value in values) / len(values)
    stddev = variance**0.5

    if stddev == 0:
        return {"count": 0, "mean": round(mean, 4), "stddev": 0.0, "anomalies": []}

    anomalies = []
    for sample in samples:
        if "value" not in sample:
            continue
        value = float(sample["value"])
        z_score = abs(value - mean) / stddev
        if z_score >= threshold_stddev:
            flagged = dict(sample)
            flagged["z_score"] = round(z_score, 4)
            anomalies.append(flagged)

    return {
        "count": len(anomalies),
        "mean": round(mean, 4),
        "stddev": round(stddev, 4),
        "threshold_stddev": threshold_stddev,
        "anomalies": anomalies,
    }
