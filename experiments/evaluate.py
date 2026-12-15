import numpy as np
from sklearn.metrics import roc_auc_score, roc_curve

from app.core.verification import cosine


def scores(groups, vectors):
    return np.array(
        [
            (int(i == j), cosine(vectors[a], vectors[b]))
            for i, (a, _) in enumerate(groups)
            for j, (_, b) in enumerate(groups)
        ]
    ).T


def select_threshold(y, s):
    values = np.unique(s)
    candidates = np.r_[-1.0, (values[1:] + values[:-1]) / 2, 1.0]

    def loss(t):
        return np.mean(s[y == 0] >= t) + np.mean(s[y == 1] < t)

    return float(min(candidates, key=loss))


def metrics(y, s, t):
    fpr, tpr, _ = roc_curve(y, s, drop_intermediate=False)
    frr = 1 - tpr
    return dict(
        threshold=t,
        accuracy=float(np.mean((s >= t) == y)),
        far=float(np.mean(s[y == 0] >= t)),
        frr=float(np.mean(s[y == 1] < t)),
        roc_auc=float(roc_auc_score(y, s)),
        eer=float(np.interp(0, fpr - frr, fpr)),
    )
