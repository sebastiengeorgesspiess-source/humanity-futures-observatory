"""Calendar-circular dry-season mean for twelve monthly climatology fields.

The statistic is a mean runoff rate, not a volume or water-supply estimate.
Missing months remain unsupported; they are never filled or interpolated.
"""
import numpy as np


def circular_dry_season(monthly):
    values = np.asarray(monthly, dtype=float)
    if values.ndim < 1 or values.shape[0] != 12:
        raise ValueError('Expected twelve ordered calendar months on axis 0')
    supported = np.isfinite(values).all(axis=0)
    windows = (values + np.roll(values, -1, axis=0)
               + np.roll(values, -2, axis=0)) / 3.0
    return np.where(supported, np.min(windows, axis=0), np.nan)
