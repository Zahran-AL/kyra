from collections import Counter

import numpy as np
import pytest

from experiments.digiface import counts, pairs, score


@pytest.mark.parametrize("subjects", [20, 50])
def test_balanced_pair_design(subjects):
    groups = np.arange(subjects * 5).reshape(subjects, 5).tolist()
    comparisons = pairs(groups)
    assert len(comparisons) == 20 * subjects
    assert len({tuple(sorted((a, b))) for a, b, _ in comparisons}) == len(comparisons)
    assert all(a != b and label == (a // 5 == b // 5) for a, b, label in comparisons)
    for target in (0, 1):
        appearances = Counter(
            k for a, b, label in comparisons if label == target for k in (a, b)
        )
        assert appearances == {i: 4 for i in range(subjects * 5)}


def test_scores_and_boundary_errors():
    vectors = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 0.0]])
    labels, values = score([(0, 1, 1), (0, 2, 0), (1, 2, 0)], vectors)
    assert counts(labels, values, 1.0) == {"false_accepts": 1, "false_rejects": 1}
    assert counts(labels, values, 0.0) == {"false_accepts": 2, "false_rejects": 0}
