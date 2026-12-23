"""A description-only scorer. ID columns are for grouping, never predictive inputs."""
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

FEATURES = ["cosine", "jaccard", "length_ratio", "common",
            "material_conflict", "location_conflict", "object_conflict"]
MATERIAL = {"glass", "plywood", "aluminium", "gypsum", "putty", "primer", "paint", "mirror"}
LOCATION = {"wall", "ceiling", "interior", "exterior"}
OBJECT = {"partition", "door", "window", "labour", "mirror", "plaster"}
LOW = 0.12


def conflict(a, b, group):
    x, y = a & group, b & group
    return int(bool(x and y and x != y))


def features(pairs, vectorizer):
    a, b = pairs.text_invoice, pairs.text_work
    va, vb = vectorizer.transform(a), vectorizer.transform(b)
    # L2-normalized rows make a dot product equal to cosine similarity.
    cos = np.clip(np.asarray(va.multiply(vb).sum(axis=1)).ravel(), 0, 1)
    rows = []
    for score, s, t in zip(cos, a, b):
        x, y = set(s.split()), set(t.split())
        common = len(x & y)
        rows.append([score, common / max(1, len(x | y)),
                     min(len(s), len(t)) / max(1, len(s), len(t)), common,
                     conflict(x, y, MATERIAL), conflict(x, y, LOCATION), conflict(x, y, OBJECT)])
    return pd.DataFrame(rows, columns=FEATURES, index=pairs.index)


def fit(train):
    # Use one document per actual line. The join repeats each one several times.
    docs = pd.concat([train.drop_duplicates("item_id").text_invoice,
                      train.drop_duplicates("line_id").text_work], ignore_index=True)
    vec = TfidfVectorizer(lowercase=False, norm="l2", smooth_idf=True).fit(docs)
    x = features(train, vec)
    clf = LogisticRegression(class_weight="balanced", max_iter=1000, random_state=2027)
    clf.fit(x, train.label)
    return {"vec": vec, "clf": clf}


def score(pairs, model):
    x = features(pairs, model["vec"])
    out = pairs.copy()
    out["cosine"] = x.cosine
    out["logistic"] = model["clf"].predict_proba(x)[:, 1]
    out["conflict"] = x[FEATURES[-3:]].any(axis=1)
    return out


def decide(top, second, cutoff, margin, conflict=False):
    if top < LOW:
        return "NO_MATCH"
    if conflict or top < cutoff or top - second < margin:
        return "REVIEW"
    return "MATCH"


def rank(scored, method):
    """One proposed candidate per line. A tie will fail the positive margin."""
    rows = []
    for item, group in scored.groupby("item_id", sort=False):
        ordered = group.sort_values(method, ascending=False, kind="stable")
        best = ordered.iloc[0]
        other = float(ordered.iloc[1][method]) if len(ordered) > 1 else 0.0
        row = dict(item_id=item, work_id=best.work_id, proposed=best.line_id,
                   top=float(best[method]), second=other, conflict=bool(best["conflict"]))
        if "label" in group.columns:
            candidates = group.loc[group.label == 1, "line_id"]
            row["truth"] = candidates.iloc[0] if len(candidates) else ""
        rows.append(row)
    return pd.DataFrame(rows)


def apply_policy(ranked, cutoff, margin):
    out = ranked.copy()
    out["decision"] = [decide(r.top, r.second, cutoff, margin, r.conflict)
                       for r in out.itertuples()]
    out["selected"] = out.proposed.where(out.decision.eq("MATCH"), "")
    if "truth" in out.columns:
        out["correct"] = (out.selected == out.truth) & out.decision.ne("REVIEW")
    return out


def predict_line(text, choices, model):
    """text and choices.text have already been normalized by clean()."""
    pairs = pd.DataFrame({"work_id": choices.work_id, "line_id": choices.line_id,
                          "item_id": "query", "text_invoice": text, "text_work": choices.text})
    rated = score(pairs, model)
    policy = model["policies"]["logistic"]
    result = apply_policy(rank(rated, "logistic"), policy["cutoff"], policy["margin"])
    return result.iloc[0].to_dict()
