import numpy as np

from experiments.evaluate import metrics, select_threshold


def test_threshold_and_errors():
    y = np.array([0, 0, 1, 1])
    s = np.array([0.2, 0.4, 0.6, 0.9])
    assert np.isclose(select_threshold(y, s), 0.5)
    report = metrics(y, s, 0.6)
    assert report["accuracy"] == report["roc_auc"] == 1 and report["eer"] == 0
    assert metrics(y, s, 0.4)["far"] == metrics(y, s, 0.8)["frr"] == 0.5
