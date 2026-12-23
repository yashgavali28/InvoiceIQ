"""Training reads train + validation only. evaluate() is a separate final step."""
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             precision_recall_fscore_support, f1_score)

from .matching import fit, score, rank, apply_policy, FEATURES
from .paths import REPORTS, MODEL, make_dirs
from .prepare import load_pairs

METHODS = ("cosine", "logistic")
GRID = [i / 100 for i in range(20, 96, 5)]


def choose(rated, method):
    # Optimize pair F1 and complete-line decisions separately.
    pair_t = max(GRID, key=lambda t: (f1_score(rated.label, rated[method] >= t, zero_division=0),
                                      -abs(t - 0.5)))
    ranked = rank(rated, method)
    trials = []
    for cutoff in GRID:
        for gap in [0.05, 0.10, 0.15, 0.20]:
            lines = apply_policy(ranked, cutoff, gap)
            wrong = (lines.decision.eq("MATCH") & ~lines.correct).sum()
            # Prefer more correct lines, then fewer false links, then a central operating point.
            trials.append((int(lines.correct.sum()), -int(wrong), -abs(cutoff-0.60),
                           -abs(gap-0.10), cutoff, gap))
    cutoff, margin = max(trials)[-2:]
    return {"pair_threshold": pair_t, "cutoff": cutoff, "margin": margin}


def train(manual=False):
    make_dirs()
    train_set = load_pairs("train", manual=manual)
    valid = load_pairs("validation")
    if set(train_set.work_id) & set(valid.work_id):
        raise ValueError("Work-order leakage between train and validation.")
    model = fit(train_set)
    val_scores = score(valid, model)
    model["policies"] = {method: choose(val_scores, method) for method in METHODS}
    model["seen_orders"] = sorted(set(train_set.work_id) | set(valid.work_id))
    model["training_labels"] = "manual" if manual else "synthetic"
    joblib.dump(model, MODEL)
    (REPORTS / "thresholds.json").write_text(json.dumps(model["policies"], indent=2), encoding="utf-8")
    pd.DataFrame({"feature": FEATURES, "weight": model["clf"].coef_[0]}).to_csv(
        REPORTS / "coefficients.csv", index=False)
    print("Saved", MODEL)
    print(json.dumps(model["policies"], indent=2))


def load_model():
    if not MODEL.exists():
        raise FileNotFoundError("Run the train stage first.")
    # Only load local artifacts you produced yourself.
    return joblib.load(MODEL)


def evaluate():
    model = load_model()
    test = load_pairs("test")
    if set(test.work_id) & set(model["seen_orders"]):
        raise ValueError("An evaluation order was already seen during development.")
    rated = score(test, model)
    results = []
    for method in METHODS:
        policy = model["policies"][method]
        pred = (rated[method] >= policy["pair_threshold"]).astype(int)
        y = rated.label
        p, r, f, _ = precision_recall_fscore_support(y, pred, average="binary", zero_division=0)
        cm = confusion_matrix(y, pred, labels=[0, 1])
        report = classification_report(y, pred, labels=[0, 1],
                                       target_names=["different", "same"], zero_division=0, digits=4)
        (REPORTS / f"{method}_classification.txt").write_text(report, encoding="utf-8")
        pd.DataFrame(cm, index=["actual_0", "actual_1"], columns=["pred_0", "pred_1"]).to_csv(
            REPORTS / f"{method}_confusion.csv")
        rated.assign(prediction=pred).loc[pred.ne(y)].to_csv(
            REPORTS / f"{method}_pair_errors.csv", index=False)
        lines = apply_policy(rank(rated, method), policy["cutoff"], policy["margin"])
        lines.to_csv(REPORTS / f"{method}_lines.csv", index=False)
        lines.loc[~lines.correct].to_csv(REPORTS / f"{method}_line_errors.csv", index=False)
        linked = lines.decision.eq("MATCH")
        results.append(dict(method=method, pairs=len(y), lines=len(lines),
                            accuracy=accuracy_score(y, pred), precision=p, recall=r, f1=f,
                            matching_accuracy=lines.correct.mean(),
                            manual_review_rate=(~linked).mean(),
                            uncertain_rate=lines.decision.eq("REVIEW").mean(),
                            wrong_links=int((linked & ~lines.correct).sum()),
                            linked_precision=lines.loc[linked, "correct"].mean() if linked.any() else np.nan))
    summary = pd.DataFrame(results)
    summary.to_csv(REPORTS / "model_metrics.csv", index=False)
    print(summary.round(4).to_string(index=False))
    print("Held-out synthetic test. Do not tune on these numbers.")


def explain():
    from .clean import normalize
    from .matching import features
    model = load_model()
    phrases = ["Gypsum plaster on walls", "Wall gypsum plaster", "Gypsum wall plastering",
               "Gypsum finish to vertical walls", "Gypsum plaster on ceiling", "Roof waterproof membrane"]
    pairs = pd.DataFrame({"phrase": phrases, "text_invoice": [normalize(s) for s in phrases],
                          "text_work": normalize(phrases[0])})
    values = features(pairs, model["vec"])
    values["model_score"] = model["clf"].predict_proba(values)[:, 1]
    print(pd.concat([pairs[["phrase", "text_invoice"]], values], axis=1).round(3).to_string(index=False))
