"""SOC-Bench scoring: accuracy, interval, reliability and reserve-aware decision metrics."""
import numpy as np
import pandas as pd


def score_platform(d: pd.DataFrame, alpha: float = 0.10, reserve: float = 10.0) -> dict:
    lo, hi = np.clip(d.lo.to_numpy(), -10, 100), np.clip(d.hi.to_numpy(), -10, 100)
    y, p = d.y.to_numpy(), d.point.to_numpy()
    cover = (y >= lo) & (y <= hi)
    wink = np.minimum(hi - lo + 2 / alpha * ((lo - y) * (y < lo) + (y - hi) * (y > hi)), 2000)
    short = np.maximum(y - hi, 0)
    t = pd.qcut(d.oat_c.rank(method="first"), 3, labels=False).to_numpy()
    k = pd.qcut(d.dist_km.rank(method="first"), 3, labels=False).to_numpy()
    cells = [cover[(t == i) & (k == j)] for i in range(3) for j in range(3)]
    cells = [c.mean() for c in cells if len(c) >= 10]
    return dict(mae=np.abs(y - p).mean(), rmse=np.sqrt(((y - p) ** 2).mean()), coverage=cover.mean(),
                width=(hi - lo).mean(), winkler=wink.mean(), upper_miss=(y > hi).mean(),
                coverage_first20=cover[:20].mean(), worst_cell=min(cells) if cells else np.nan,
                cell_gap=np.mean(np.abs(np.array(cells) - (1 - alpha))) if cells else np.nan,
                severe_violation=(short > 5).mean(), mean_shortfall=short.mean(),
                over_reservation=np.maximum(hi - y, 0).mean())


def score(results: dict, alpha: float = 0.10) -> pd.DataFrame:
    """Per-platform table plus the macro average and worst-platform coverage."""
    T = pd.DataFrame({p: score_platform(d, alpha) for p, d in results.items()}).T
    T.loc["macro"] = T.mean()
    T.loc["macro", "worst_platform_coverage"] = T.drop(index="macro").coverage.min()
    return T
