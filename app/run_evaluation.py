from app.evaluation_dataset import EVALUATION_DATASET
from app.matching import rank_agents_hybrid
from app.evaluation import (
    precision_at_k,
    recall_at_k,
    mean_reciprocal_rank
)


def run_evaluation():
    precision_scores = []
    recall_scores = []
    reciprocal_ranks = []

    print("\nAI AGENT MATCHING SCORE ANALYSIS")
    print("=" * 60)

    for index, scenario in enumerate(EVALUATION_DATASET, start=1):
        results = rank_agents_hybrid(
            scenario["post"],
            scenario["agents"]
        )

        ranked_ids = [agent["agent_id"] for agent in results]
        relevant_ids = scenario["relevant_agent_ids"]

        precision = precision_at_k(ranked_ids, relevant_ids, 3)
        recall = recall_at_k(ranked_ids, relevant_ids, 3)
        mrr = mean_reciprocal_rank(ranked_ids, relevant_ids)

        precision_scores.append(precision)
        recall_scores.append(recall)
        reciprocal_ranks.append(mrr)

        print(f"\nScenario {index}: {scenario['post']}")

        for rank, agent in enumerate(results, start=1):
            print(
                f"Rank {rank}: {agent['name']} "
                f"| Keyword: {agent['keyword_score']:.3f} "
                f"| Semantic: {agent['semantic_score']:.3f} "
                f"| Final: {agent['final_score']:.3f}"
            )

        print(f"Relevant agent IDs: {sorted(relevant_ids)}")

    print("\n" + "=" * 60)
    print("OVERALL RESULTS")
    print(f"Average Precision@3: {sum(precision_scores) / len(precision_scores):.3f}")
    print(f"Average Recall@3: {sum(recall_scores) / len(recall_scores):.3f}")
    print(f"Mean Reciprocal Rank: {sum(reciprocal_ranks) / len(reciprocal_ranks):.3f}")
    print("=" * 60)


if __name__ == "__main__":
    run_evaluation()
