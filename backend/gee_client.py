#!/usr/bin/env python3
"""
Earth Engine client utilities for Open Buildings Temporal V1
"""

from typing import Dict, Any
import os
from pathlib import Path
import ee

_EE_INITIALIZED = False


def _initialize_ee() -> None:
    global _EE_INITIALIZED
    if _EE_INITIALIZED:
        return
    project = (
        os.environ.get("EE_PROJECT")
        or os.environ.get("GOOGLE_CLOUD_PROJECT")
        or os.environ.get("GCLOUD_PROJECT")
        or "my-project"
    )
    try:
        ee.Initialize(project=project)
        _EE_INITIALIZED = True
    except Exception as e:
        raise RuntimeError(f"Earth Engine initialization failed: {str(e)}. Ensure EE authentication (run 'earthengine authenticate') and project are configured.") from e


def get_height_trend(lat: float, lon: float, radius_m: int = 1000) -> Dict[str, Any]:
    _initialize_ee()

    point = ee.Geometry.Point([lon, lat])
    region = point.buffer(radius_m)

    col = ee.ImageCollection("GOOGLE/Research/open-buildings-temporal/v1")

    try:
        ts_list = (
            col.filterBounds(region)
            .aggregate_array("system:time_start")
            .distinct()
            .sort()
            .getInfo()
        )
    except Exception as e:
        return {
            "trend": "unknown",
            "error": f"Failed to list timestamps: {str(e)}",
        }

    if not ts_list or len(ts_list) < 2:
        return {"trend": "unknown", "reason": "insufficient_temporal_coverage"}

    ts_prev, ts_curr = ts_list[-2], ts_list[-1]

    def mean_height_for_ts(millis: int) -> float:
        mosaic = col.filter(ee.Filter.eq("system:time_start", millis)).mosaic()
        presence = mosaic.select("building_presence").gt(0.5)
        height = mosaic.select("building_height").updateMask(presence)
        value = (
            height.reduceRegion(
                reducer=ee.Reducer.mean(), geometry=region, scale=10, maxPixels=1_000_000_000
            )
            .get("building_height")
            .getInfo()
        )
        return float(value) if value is not None else 0.0

    try:
        prev_mean = mean_height_for_ts(ts_prev)
        curr_mean = mean_height_for_ts(ts_curr)
    except Exception as e:
        return {
            "trend": "unknown",
            "error": f"Failed to compute mean heights: {str(e)}",
        }

    diff = curr_mean - prev_mean
    if diff > 0.5:
        trend = "increasing"
    elif diff < -0.5:
        trend = "decreasing"
    else:
        trend = "stable"

    return {
        "previous_mean_m": prev_mean,
        "latest_mean_m": curr_mean,
        "diff_m": diff,
        "trend": trend,
    }


