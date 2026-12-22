"""Local ridge regression baseline. Only numeric JSON is persisted."""
from pathlib import Path
import json
import numpy as np

FIELDS = "cgpa gre_score toefl_score sop_strength lor_strength research work_exp university_tier category_advantage domain_enc country_enc year".split()
PATH = Path("models/baseline.json")


def train():
    import pandas as pd
    data = pd.read_csv("master_dataset.csv").dropna(subset=["admission_chance"])
    if len(data) < 10:
        raise ValueError("Need at least ten labeled rows")
    split = np.random.default_rng(42).permutation(len(data))
    test, train = np.split(split, [len(data)//5])
    x = data[FIELDS].to_numpy(dtype=float)
    y = data.admission_chance.to_numpy(dtype=float)
    center = np.nanmean(x[train], axis=0)
    scale = np.nanstd(x[train], axis=0)
    scale[scale == 0] = 1
    z = np.where(np.isnan(x), 0, (x-center)/scale)
    bias = float(y[train].mean())
    a = z[train]
    coef = np.linalg.solve(a.T @ a + np.eye(len(FIELDS)), a.T @ (y[train]-bias))
    pred = np.clip(z[test] @ coef + bias, 0, 1)
    model = dict(center=center.tolist(), scale=scale.tolist(), coef=coef.tolist(),
                 bias=bias, test_rows=len(test), mae=float(np.abs(pred-y[test]).mean()))
    PATH.parent.mkdir(exist_ok=True)
    PATH.write_text(json.dumps(model, allow_nan=False), encoding="utf8")
    print("Held-out rows:", len(test), "MAE:", model["mae"])


def score(values):
    model = json.loads(PATH.read_text(encoding="utf8"))
    x = np.asarray(values, dtype=float)
    if not np.isfinite(x).all() or not 0 <= x[0] <= 10:
        raise ValueError("Expected finite scores and CGPA between 0 and 10")
    z = (x - model["center"]) / model["scale"]
    return float(np.clip(z @ model["coef"] + model["bias"], 0, 1))


if __name__ == "__main__":
    train()
