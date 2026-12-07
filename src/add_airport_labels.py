"""Add readable BTS airport labels to analysis and robustness outputs."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def load_lookup(path: Path) -> pd.DataFrame:
    lookup = pd.read_csv(path, dtype=str)
    lookup = lookup.rename(columns={"Code": "airport"})
    lookup["airport"] = lookup["airport"].str.strip()
    parts = lookup["Description"].str.split(":", n=1, expand=True)
    city_region = parts[0].str.strip()
    lookup["airport_name"] = parts[1].fillna(parts[0]).str.strip()
    city_parts = city_region.str.rsplit(", ", n=1, expand=True)
    lookup["city"] = city_parts[0].str.strip()
    lookup["state_or_country"] = city_parts[1].fillna("").str.strip()
    lookup["airport_label"] = (
        lookup["city"] + ", " + lookup["state_or_country"] + " - " + lookup["airport_name"]
    ).str.strip(" ,-")
    return lookup[["airport", "airport_label", "city", "state_or_country", "airport_name"]].drop_duplicates("airport")


def enrich_year(year: int, data_dir: Path, lookup: pd.DataFrame) -> None:
    processed = data_dir / str(year) / "processed"
    analysis_dir = processed / "analysis"
    robustness_dir = processed / "robustness"
    centrality_path = analysis_dir / f"centrality_communities_{year}.csv"
    centrality = pd.read_csv(centrality_path, dtype={"airport": str})
    centrality = centrality.merge(lookup, on="airport", how="left")
    centrality.to_csv(analysis_dir / f"centrality_communities_labeled_{year}.csv", index=False)

    critical_path = robustness_dir / f"critical_airports_{year}.csv"
    critical = pd.read_csv(critical_path, dtype={"airport": str})
    critical = critical.merge(lookup, on="airport", how="left")
    critical.to_csv(robustness_dir / f"critical_airports_labeled_{year}.csv", index=False)

    for network_file in [
        processed / "network" / f"airport_network_{year}.graphml",
        processed / "network" / f"airport_network_largest_component_{year}.graphml",
    ]:
        import networkx as nx
        graph = nx.read_graphml(network_file)
        for airport in graph.nodes:
            match = lookup.loc[lookup["airport"] == str(airport)]
            graph.nodes[airport]["airport_label"] = match.iloc[0]["airport_label"] if not match.empty else str(airport)
        nx.write_graphml(graph, network_file)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--years", nargs="+", type=int, default=[2025, 2026])
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--lookup", type=Path, default=Path("data/L_AIRPORT_ID.csv"))
    args = parser.parse_args()
    lookup = load_lookup(args.lookup)
    lookup.to_csv(args.data_dir / "airport_labels.csv", index=False)
    for year in args.years:
        enrich_year(year, args.data_dir, lookup)
    print(f"Wrote labels for {len(lookup)} BTS airport IDs")


if __name__ == "__main__":
    main()
