from app.evaluation_dataset import EVALUATION_DATASET
from app.matching import rank_agents_hybrid


THRESHOLDS = [0.45, 0.48, 0.50, 0.52, 0.55]


def evaluate_thresholds():
    print("\nCalculating rankings once for each scenario...")

    cached_results = []

    for scenario in EVALUATION_DATASET:
        results = rank_agents_hybrid(
            scenario["post"],
            scenario["agents"]
        )

        cached_results.append({
            "results": results,
            "relevant_ids": scenario["relevant_agent_ids"]
        })

    print("\nMATCHING THRESHOLD EXPERIMENT")
    print("=" * 65)

    for threshold in THRESHOLDS:
        total_recommendations = 0
        total_relevant = 0
        total_possible_relevant = 0

        for scenario in cached_results:
            filtered = [
                agent for agent in scenario["results"]
                if agent["final_score"] >= threshold
            ]

            relevant_ids = scenario["relevant_ids"]

            total_recommendations += len(filtered)

            total_relevant += sum(
                1 for agent in filtered
                if agent["agent_id"] in relevant_ids
            )

            total_possible_relevant += len(relevant_ids)

        precision = (
            total_relevant / total_recommendations
            if total_recommendations else 0.0
        )

        recall = (
            total_relevant / total_possible_relevant
            if total_possible_relevant else 0.0
        )

        print(f"\nThreshold: {threshold:.2f}")
        print(f"Recommendations: {total_recommendations}")
        print(f"Relevant recommendations: {total_relevant}")
        print(f"Precision: {precision:.3f}")
        print(f"Recall: {recall:.3f}")

    print("\n" + "=" * 65)


if __name__ == "__main__":
    evaluate_thresholds()
