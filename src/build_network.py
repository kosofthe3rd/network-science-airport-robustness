"""Build and save reusable NetworkX airport graphs for each study year."""

from __future__ import annotations

import argparse
import json
import pickle
from pathlib import Path

import networkx as nx
import pandas as pd


def build_graph(edge_path: Path) -> nx.Graph:
    edges = pd.read_csv(edge_path)
    graph = nx.Graph(name=f"US domestic passenger airport network from {edge_path.stem}")
    for row in edges.itertuples(index=False):
        graph.add_edge(
            str(int(row.airport_a)),
            str(int(row.airport_b)),
            weight=float(row.weight),
            passengers=float(row.passengers),
        )
    components = sorted(nx.connected_components(graph), key=len, reverse=True)
    component_lookup = {}
    for component_id, component in enumerate(components):
        for airport in component:
            component_lookup[airport] = component_id
    for airport in graph.nodes:
        graph.nodes[airport]["component"] = component_lookup[airport]
        graph.nodes[airport]["largest_component"] = int(component_lookup[airport] == 0)
        graph.nodes[airport]["degree"] = int(graph.degree(airport))
        graph.nodes[airport]["strength"] = float(graph.degree(airport, weight="weight"))
        graph.nodes[airport]["passenger_total"] = float(graph.degree(airport, weight="passengers"))
    graph.graph["network_type"] = "undirected weighted domestic passenger airport network"
    graph.graph["weight_definition"] = "performed departures aggregated across directions"
    graph.graph["node_identifier"] = "BTS airport ID"
    return graph


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--years", nargs="+", type=int, default=[2025, 2026])
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    args = parser.parse_args()
    for year in args.years:
        processed = args.data_dir / str(year) / "processed"
        output = processed / "network"
        output.mkdir(exist_ok=True)
        graph = build_graph(processed / f"airport_edges_{year}.csv")
        largest_nodes = max(nx.connected_components(graph), key=len)
        largest = graph.subgraph(largest_nodes).copy()

        nx.write_graphml(graph, output / f"airport_network_{year}.graphml")
        nx.write_graphml(largest, output / f"airport_network_largest_component_{year}.graphml")
        with (output / f"airport_network_{year}.pickle").open("wb") as stream:
            pickle.dump(graph, stream, protocol=pickle.HIGHEST_PROTOCOL)
        summary = {
            "year": year,
            "nodes": graph.number_of_nodes(),
            "edges": graph.number_of_edges(),
            "components": nx.number_connected_components(graph),
            "largest_component_nodes": largest.number_of_nodes(),
            "largest_component_edges": largest.number_of_edges(),
            "weight": "performed departures",
            "passenger_attribute": "aggregated passengers",
        }
        (output / f"network_summary_{year}.json").write_text(json.dumps(summary, indent=2))
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
