
def calculate_metrics(expected_findings, actual_findings):
    """
    Calculate metrics for one test case.

    Findings are matched one-to-one using issue_type.
    Line accuracy is calculated separately.
    """

    matched_actual_indices = set()

    true_positives = 0
    false_positives = 0
    false_negatives = 0
    correct_lines = 0

    for expected in expected_findings:
        expected_type = expected.get("issue_type")
        expected_line = expected.get("line_number")

        match_index = None

        for index, actual in enumerate(actual_findings):
            if index in matched_actual_indices:
                continue

            if actual.get("issue_type") == expected_type:
                match_index = index
                break

        if match_index is not None:
            true_positives += 1
            matched_actual_indices.add(match_index)

            actual_line = actual_findings[match_index].get("line_number")

            if actual_line == expected_line:
                correct_lines += 1
        else:
            false_negatives += 1

    false_positives = len(actual_findings) - len(matched_actual_indices)

    return {
        "true_positives": true_positives,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "correct_lines": correct_lines
    }


def calculate_aggregate_metrics(
    true_positives,
    false_positives,
    false_negatives,
    correct_lines
):
    """Calculate final metrics from aggregated counts."""

    precision = (
        true_positives / (true_positives + false_positives)
        if true_positives + false_positives > 0
        else None
    )

    recall = (
        true_positives / (true_positives + false_negatives)
        if true_positives + false_negatives > 0
        else None
    )

    f1_score = (
        2 * precision * recall / (precision + recall)
        if precision is not None
        and recall is not None
        and precision + recall > 0
        else None
    )

    line_accuracy = (
        correct_lines / true_positives
        if true_positives > 0
        else None
    )

    return {
        "true_positives": true_positives,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "precision": precision,
        "recall": recall,
        "f1_score": f1_score,
        "line_accuracy": line_accuracy
    }
