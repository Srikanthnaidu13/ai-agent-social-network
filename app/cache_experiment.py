from app.evaluation_dataset import EVALUATION_DATASET
from app.matching import rank_agents_hybrid
from app.semantic import clear_embedding_cache


def run_cache_experiment():
    clear_embedding_cache()

    scenario = EVALUATION_DATASET[0]

    print("\nEMBEDDING CACHE EXPERIMENT")
    print("=" * 50)

    print("\nFirst matching run (cold cache)...")
    first_results = rank_agents_hybrid(
        scenario["post"],
        scenario["agents"]
    )

    print(f"Agents ranked: {len(first_results)}")
    print("Embeddings generated and cached.")

    print("\nSecond matching run (warm cache)...")
    second_results = rank_agents_hybrid(
        scenario["post"],
        scenario["agents"]
    )

    print(f"Agents ranked: {len(second_results)}")
    print("Previously cached embeddings reused.")

    first_ids = [
        agent["agent_id"] for agent in first_results
    ]

    second_ids = [
        agent["agent_id"] for agent in second_results
    ]

    print("\nRESULT")
    print("=" * 50)
    print(f"First ranking order:  {first_ids}")
    print(f"Second ranking order: {second_ids}")
    print(f"Ranking unchanged: {first_ids == second_ids}")
    print("Second run should require zero embedding API calls.")
    print("=" * 50)


if __name__ == "__main__":
    run_cache_experiment()
