"""Evaluate a tiny deterministic cosine-ranking fixture using only the standard library."""

import json
import math
from pathlib import Path

FIXTURE = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "retrieval_evaluation.json"


def cosine_distance(first: list[float], second: list[float]) -> float:
    dot = sum(left * right for left, right in zip(first, second, strict=True))
    first_norm = math.sqrt(sum(value * value for value in first))
    second_norm = math.sqrt(sum(value * value for value in second))
    if first_norm == 0 or second_norm == 0:
        return 1.0
    return 1.0 - dot / (first_norm * second_norm)


def evaluate() -> dict[str, object]:
    dataset = json.loads(FIXTURE.read_text(encoding="utf-8"))
    chunks = dataset["chunks"]
    case_results = []
    for case in dataset["cases"]:
        ranked = sorted(
            chunks,
            key=lambda chunk: cosine_distance(case["query_vector"], chunk["vector"]),
        )[: case["top_k"]]
        actual = [chunk["chunk_id"] for chunk in ranked]
        relevant = set(case["expected_relevant_chunk_ids"])
        hits = sum(chunk_id in relevant for chunk_id in actual)
        precision = hits / case["top_k"]
        recall = hits / len(relevant) if relevant else 0.0
        case_results.append(
            {
                "question": case["question"],
                "actual_retrieved_chunk_ids": actual,
                "precision_at_k": precision,
                "recall_at_k": recall,
            }
        )

    case_count = len(case_results)
    mean_precision = sum(item["precision_at_k"] for item in case_results) / case_count
    mean_recall = sum(item["recall_at_k"] for item in case_results) / case_count
    output = {
        "cases": case_results,
        "mean_precision_at_k": mean_precision,
        "mean_recall_at_k": mean_recall,
    }
    expected = {
        "cases": [
            {
                "actual_retrieved_chunk_ids": case["actual_retrieved_chunk_ids"],
                "precision_at_k": case["precision_at_k"],
                "recall_at_k": case["recall_at_k"],
            }
            for case in dataset["cases"]
        ],
        "mean_precision_at_k": dataset["mean_precision_at_k"],
        "mean_recall_at_k": dataset["mean_recall_at_k"],
    }
    actual_summary = {
        "cases": [
            {key: item[key] for key in ("actual_retrieved_chunk_ids", "precision_at_k", "recall_at_k")}
            for item in case_results
        ],
        "mean_precision_at_k": round(mean_precision, 10),
        "mean_recall_at_k": round(mean_recall, 10),
    }
    if actual_summary != expected:
        raise AssertionError(f"Fixture results differ from the recorded evaluation: {output}")
    return output


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
