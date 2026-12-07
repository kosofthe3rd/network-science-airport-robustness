"""Airport-removal robustness experiments for the cleaned BTS networks."""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import networkx as nx
import pandas as pd


SEED = 42


def load_largest_component(edge_path: Path) -> nx.Graph:
    edges = pd.read_csv(edge_path)
    graph = nx.Graph()
    for row in edges.itertuples(index=False):
        graph.add_edge(int(row.airport_a), int(row.airport_b), weight=float(row.weight))
    largest_nodes = max(nx.connected_components(graph), key=len)
    return graph.subgraph(largest_nodes).copy()


def connectivity_metrics(graph: nx.Graph, original_nodes: int, include_paths: bool = True) -> dict[str, float]:
    n = graph.number_of_nodes()
    if n == 0:
        return {
            "nodes_remaining": 0,
            "largest_component_fraction": 0.0,
            "reachable_pair_fraction": 0.0,
            "global_efficiency": 0.0,
            "average_connected_path_length": None,
            "components": 0,
        }
    components = list(nx.connected_components(graph))
    pair_denominator = n * (n - 1)
    reachable_pairs = sum(len(c) * (len(c) - 1) for c in components)
    total_distance = 0.0
    connected_pairs = 0
    reciprocal_distance = 0.0
    if include_paths:
        for component in components:
            subgraph = graph.subgraph(component)
            for source, distances in nx.all_pairs_shortest_path_length(subgraph):
                for target, distance in distances.items():
                    if source != target:
                        total_distance += distance
                        connected_pairs += 1
                        reciprocal_distance += 1.0 / distance
    return {
        "nodes_remaining": n,
        "largest_component_fraction": len(max(components, key=len)) / original_nodes,
        "reachable_pair_fraction": reachable_pairs / pair_denominator if pair_denominator else 1.0,
        "global_efficiency": reciprocal_distance / pair_denominator if include_paths and pair_denominator else None,
        "average_connected_path_length": total_distance / connected_pairs if include_paths and connected_pairs else None,
        "components": len(components),
    }


def individual_removals(graph: nx.Graph, top_path_k: int) -> tuple[pd.DataFrame, list[int]]:
    original_nodes = graph.number_of_nodes()
    rows = []
    for airport in graph.nodes():
        reduced = graph.copy()
        reduced.remove_node(airport)
        metrics = connectivity_metrics(reduced, original_nodes, include_paths=False)
        rows.append({"airport": airport, **metrics})
    result = pd.DataFrame(rows)
    result["largest_component_loss"] = 1.0 - result["largest_component_fraction"]
    result = result.sort_values(
        ["largest_component_loss", "reachable_pair_fraction", "global_efficiency"],
        ascending=[False, True, True],
    ).reset_index(drop=True)
    return result, result.head(top_path_k)["airport"].astype(int).tolist()


def choose_airport(graph: nx.Graph, strategy: str, remaining: set[int], rng: random.Random) -> int:
    subgraph = graph.subgraph(remaining)
    if strategy == "random":
        return rng.choice(sorted(remaining))
    if strategy == "static_degree":
        return max(remaining, key=lambda node: (graph.degree(node), -node))
    if strategy == "static_strength":
        return max(remaining, key=lambda node: (graph.degree(node, weight="weight"), -node))
    if strategy == "static_betweenness":
        raise ValueError("Static strategies require a precomputed ranking")
    if strategy == "dynamic_degree":
        return max(remaining, key=lambda node: (subgraph.degree(node), -node))
    if strategy == "dynamic_strength":
        return max(remaining, key=lambda node: (subgraph.degree(node, weight="weight"), -node))
    if strategy == "dynamic_betweenness":
        sample_size = min(100, subgraph.number_of_nodes())
        scores = nx.betweenness_centrality(subgraph, k=sample_size, normalized=True, seed=SEED)
        return max(remaining, key=lambda node: (scores[node], -node))
    raise ValueError(f"Unknown strategy: {strategy}")


def sequential_removal(
    graph: nx.Graph,
    strategy: str,
    max_fraction: float,
    checkpoint_fraction: float,
    seed: int,
) -> pd.DataFrame:
    original_nodes = graph.number_of_nodes()
    remove_count = max(1, int(original_nodes * max_fraction))
    checkpoint = max(1, int(original_nodes * checkpoint_fraction))
    rng = random.Random(seed)
    remaining = set(graph.nodes())
    static_order = None
    if strategy == "static_degree":
        static_order = [node for node, _ in sorted(graph.degree(), key=lambda item: (-item[1], item[0]))]
    elif strategy == "static_strength":
        static_order = [node for node, _ in sorted(graph.degree(weight="weight"), key=lambda item: (-item[1], item[0]))]
    elif strategy == "static_betweenness":
        sample_size = min(100, graph.number_of_nodes())
        scores = nx.betweenness_centrality(graph, k=sample_size, normalized=True, seed=SEED)
        static_order = [node for node, _ in sorted(scores.items(), key=lambda item: (-item[1], item[0]))]

    rows = []
    for removed_count in range(remove_count + 1):
        if removed_count == 0 or removed_count % checkpoint == 0 or removed_count == remove_count:
            current = graph.subgraph(remaining).copy()
            metrics = connectivity_metrics(current, original_nodes, include_paths=False)
            rows.append({
                "strategy": strategy,
                "seed": seed,
                "removed_count": removed_count,
                "removed_fraction": removed_count / original_nodes,
                **metrics,
            })
        if removed_count == remove_count:
            break
        if static_order is not None:
            airport = static_order[removed_count]
        else:
            airport = choose_airport(graph, strategy, remaining, rng)
        remaining.remove(airport)
    return pd.DataFrame(rows)


def area_under_curve(frame: pd.DataFrame) -> float:
    ordered = frame.sort_values("removed_fraction")
    return float(__import__("numpy").trapz(ordered["largest_component_fraction"], ordered["removed_fraction"]))


def run_year(year: int, data_dir: Path, max_fraction: float) -> dict:
    processed = data_dir / str(year) / "processed"
    graph = load_largest_component(processed / f"airport_edges_{year}.csv")
    output = processed / "robustness"
    output.mkdir(exist_ok=True)

    individual, path_candidates = individual_removals(graph, top_path_k=25)
    individual.to_csv(output / f"individual_removals_{year}.csv", index=False)

    strategies = [
        "random",
        "static_degree",
        "dynamic_degree",
        "static_strength",
        "dynamic_strength",
        "static_betweenness",
        "dynamic_betweenness",
    ]
    sequential = pd.concat(
        [sequential_removal(graph, strategy, max_fraction, 0.01, SEED) for strategy in strategies],
        ignore_index=True,
    )
    sequential["auc_largest_component"] = sequential.groupby("strategy", group_keys=False).apply(
        lambda group: area_under_curve(group)
    ).reindex(sequential["strategy"]).to_numpy()
    sequential.to_csv(output / f"sequential_removals_{year}.csv", index=False)

    auc = {
        strategy: area_under_curve(group)
        for strategy, group in sequential.groupby("strategy")
    }
    summary = {
        "year": year,
        "nodes_analyzed": graph.number_of_nodes(),
        "edges_analyzed": graph.number_of_edges(),
        "max_removal_fraction": max_fraction,
        "individual_removal_top_10": individual.head(10).to_dict("records"),
        "path_metric_candidates": path_candidates,
        "auc_largest_component": auc,
    }
    (output / f"robustness_summary_{year}.json").write_text(json.dumps(summary, indent=2))
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--years", nargs="+", type=int, default=[2025, 2026])
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--max-fraction", type=float, default=0.10)
    args = parser.parse_args()
    for year in args.years:
        print(json.dumps(run_year(year, args.data_dir, args.max_fraction), indent=2))


if __name__ == "__main__":
    main()
