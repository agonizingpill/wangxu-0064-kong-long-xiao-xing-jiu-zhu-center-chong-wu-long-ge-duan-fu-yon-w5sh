"""Fit a Box-Cox Gaussian deflection baseline in the known empty-fixture condition."""
import numpy as np
from scipy.special import boxcox as transformed_value
from scipy.stats import boxcox, norm

from core.errors import DomainError
from domain.clean_reference import fingerprint

MAX_FIXTURE_DEFLECTION_MM = 4.8


def compare(history, value):
    y = np.array([float(row["deflection_mm"]) for row in history])
    if len(y) < 18 or len({row["sanitation_batch"] for row in history}) < 2 or np.ptp(y) < .12:
        raise DomainError(409, "Need 18 varied cleaned-fixture readings across two sanitation batches")
    converted, power = boxcox(y)
    average = float(np.mean(converted))
    variation = float(np.std(converted, ddof=1))
    z_score = float((transformed_value(value, power) - average) / variation)
    empirical_tail = float(2 * norm.sf(abs(z_score)))
    return {
        "method": "box_cox_gaussian_deflection", "count": len(history), "reference_sha256": fingerprint(history),
        "lambda": round(float(power), 5), "transformed_mean": round(average, 5),
        "transformed_std": round(variation, 5), "z_score": round(z_score, 5),
        "modeled_tail": round(empirical_tail, 6), "deflection_mm": value,
        "finding": "within_reference" if abs(z_score) <= 2.8 and value <= MAX_FIXTURE_DEFLECTION_MM else "hold",
    }
