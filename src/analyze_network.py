"""Analyze cleaned BTS airport networks for one or more study years."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import networkx as nx
import pandas as pd


SEED = 42


def load_graph(edge_path: Path) -> nx.Graph:
    edges = pd.read_csv(edge_path)
    required = {"airport_a", "airport_b", "weight", "passengers"}
    missing = required - set(edges.columns)
    if missing:
        raise ValueError(f"Missing edge columns: {sorted(missing)}")
    graph = nx.Graph()
    for row in edges.itertuples(index=False):
        graph.add_edge(
            int(row.airport_a),
            int(row.airport_b),
            weight=float(row.weight),
            passengers=float(row.passengers),
        )
    return graph


def safe_spearman(left: pd.Series, right: pd.Series) -> float | None:
    joined = pd.concat([left.rename("left"), right.rename("right")], axis=1).dropna()
    if len(joined) < 3 or joined["left"].nunique() < 2 or joined["right"].nunique() < 2:
        return None
    left_rank = joined["left"].rank(method="average")
    right_rank = joined["right"].rank(method="average")
    return float(left_rank.corr(right_rank))


def analyze(graph: nx.Graph, year: int) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    components = sorted(nx.connected_components(graph), key=len, reverse=True)
    largest = graph.subgraph(components[0]).copy()

    degree = dict(largest.degree())
    strength = dict(largest.degree(weight="weight"))
    betweenness = nx.betweenness_centrality(largest, normalized=True)
    closeness = nx.closeness_centrality(largest)
    eigenvector = nx.eigenvector_centrality(largest, weight="weight", max_iter=2000)
    core = nx.core_number(largest)

    try:
        communities = nx.community.louvain_communities(largest, weight="weight", seed=SEED)
        community_method = "louvain"
        modularity = nx.community.modularity(largest, communities, weight="weight")
    except AttributeError:
        communities = list(nx.community.greedy_modularity_communities(largest, weight="weight"))
        community_method = "greedy_modularity_fallback"
        modularity = nx.community.modularity(largest, communities, weight="weight")

    community_id: dict[int, int] = {}
    community_size: dict[int, int] = {}
    for cid, members in enumerate(sorted(communities, key=lambda c: (-len(c), min(c)))):
        community_size[cid] = len(members)
        for node in members:
            community_id[node] = cid

    rankings = pd.DataFrame.from_dict({
        node: {
            "airport": node,
            "degree": degree[node],
            "strength": strength[node],
            "betweenness": betweenness[node],
            "closeness": closeness[node],
            "eigenvector": eigenvector[node],
            "k_core": core[node],
            "community": community_id[node],
        }
        for node in largest.nodes()
    }, orient="index").reset_index(drop=True)
    rankings["community_size"] = rankings["community"].map(community_size)
    rankings["rank_degree"] = rankings["degree"].rank(method="min", ascending=False).astype(int)
    rankings["rank_strength"] = rankings["strength"].rank(method="min", ascending=False).astype(int)
    rankings["rank_betweenness"] = rankings["betweenness"].rank(method="min", ascending=False).astype(int)
    rankings = rankings.sort_values("rank_betweenness")

    community_table = (
        rankings.groupby(["community", "community_size"], as_index=False)
        .agg(
            airports=("airport", "count"),
            total_strength=("strength", "sum"),
            mean_degree=("degree", "mean"),
            mean_betweenness=("betweenness", "mean"),
        )
        .sort_values("community_size", ascending=False)
    )
    summary = {
        "year": year,
        "nodes_all_components": graph.number_of_nodes(),
        "edges_all_components": graph.number_of_edges(),
        "components": len(components),
        "largest_component_nodes": largest.number_of_nodes(),
        "largest_component_edges": largest.number_of_edges(),
        "largest_component_fraction": largest.number_of_nodes() / graph.number_of_nodes(),
        "community_method": community_method,
        "communities": len(communities),
        "modularity": float(modularity),
        "leiden_status": "not installed; optional sensitivity analysis",
        "centrality_correlations": {
            "degree_strength": safe_spearman(rankings["degree"], rankings["strength"]),
            "degree_betweenness": safe_spearman(rankings["degree"], rankings["betweenness"]),
            "strength_betweenness": safe_spearman(rankings["strength"], rankings["betweenness"]),
        },
    }
    return rankings, community_table, summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--years", nargs="+", type=int, default=[2025, 2026])
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    args = parser.parse_args()

    for year in args.years:
        processed = args.data_dir / str(year) / "processed"
        edge_path = processed / f"airport_edges_{year}.csv"
        graph = load_graph(edge_path)
        rankings, community_table, summary = analyze(graph, year)
        output = processed / "analysis"
        output.mkdir(exist_ok=True)
        rankings.to_csv(output / f"centrality_communities_{year}.csv", index=False)
        community_table.to_csv(output / f"communities_{year}.csv", index=False)
        (output / f"network_summary_{year}.json").write_text(json.dumps(summary, indent=2))
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
