"""Compare ridge to a training mean using disjoint profiles and years."""
import numpy as np
import pandas as pd
from baseline import FIELDS


def evaluate(frame, train, test, label):
    x = frame[FIELDS].to_numpy(float)
    y = frame.admission_chance.to_numpy(float)
    if train.sum() < 2 or test.sum() < 2:
        raise ValueError("Insufficient data for evaluation")
    mu = np.nanmean(x[train], axis=0)
    scale = np.nanstd(x[train], axis=0)
    z = np.nan_to_num((x - mu) / np.where(scale > 0, scale, 1))
    bias = y[train].mean()
    a = z[train]
    w = np.linalg.solve(a.T @ a + np.eye(len(FIELDS)), a.T @ (y[train] - bias))
    pred = np.clip(z[test] @ w + bias, 0, 1)
    err = np.abs(pred - y[test])
    if not np.isfinite(err).all():
        raise ValueError("Nonfinite errors")
    print(f"RESULT {label} train={train.sum()} test={test.sum()} "
          f"MAE={err.mean():.5f} RMSE={np.sqrt(np.mean(err**2)):.5f} "
          f"p90={np.quantile(err, .9):.5f} mean_baseline_MAE={np.abs(y[test]-bias).mean():.5f}")


if __name__ == "__main__":
    data = pd.read_csv("master_dataset.csv").dropna(subset=["admission_chance", "year"])
    profiles = pd.util.hash_pandas_object(data[FIELDS[:-1]], index=False)
    test = (profiles % 5 == 0).to_numpy()
    evaluate(data, ~test, test, "disjoint_features")
    if data.year.nunique() > 1:
        last = data.year.max()
        test = (data.year == last).to_numpy()
        train = (~test) & (~profiles.isin(profiles[test]).to_numpy())
        evaluate(data, train, test, f"unseen_features_year_{last}")
    else:
        print("RESULT single year, temporal holdout unavailable")
