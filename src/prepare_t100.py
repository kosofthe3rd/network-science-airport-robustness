"""Prepare BTS T-100 Domestic Segment files for the airport-network project."""

from __future__ import annotations

import argparse
import json
import re
import zipfile
from pathlib import Path

import pandas as pd


ALIASES = {
    "origin": ["origin", "ORIGIN", "Origin", "ORIGIN_AIRPORT_ID"],
    "destination": ["destination", "DEST", "DESTINATION", "Destination", "DEST_AIRPORT_ID"],
    "departures": ["departures", "DEPARTURES_PERFORMED", "DepPerformed", "DEPARTURES PERFORMED"],
    "passengers": ["passengers", "PASSENGERS", "Passengers"],
}


def canonical_columns(frame: pd.DataFrame) -> pd.DataFrame:
    normalized = {re.sub(r"[^A-Z0-9]", "", str(c).upper()): c for c in frame.columns}
    rename: dict[str, str] = {}
    for target, candidates in ALIASES.items():
        for candidate in candidates:
            key = re.sub(r"[^A-Z0-9]", "", candidate.upper())
            if key in normalized:
                rename[normalized[key]] = target
                break
    missing = [name for name in ("origin", "destination", "departures") if name not in rename.values()]
    if missing:
        raise ValueError(f"Missing required T-100 columns: {missing}. Found: {list(frame.columns)}")
    return frame.rename(columns=rename)


def read_tables(input_dir: Path) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    paths = sorted(input_dir.glob("*.csv")) + sorted(input_dir.glob("*.csv.gz"))
    for path in paths:
        frames.append(canonical_columns(pd.read_csv(path, low_memory=False)))
    for path in sorted(input_dir.glob("*.zip")):
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                if name.lower().endswith((".csv", ".csv.gz")):
                    with archive.open(name) as stream:
                        frames.append(canonical_columns(pd.read_csv(stream, low_memory=False)))
    if not frames:
        raise FileNotFoundError(f"No CSV, CSV.GZ, or ZIP files found in {input_dir}")
    return pd.concat(frames, ignore_index=True, sort=False)


def prepare(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    frame = canonical_columns(frame)
    frame["origin"] = frame["origin"].astype("string").str.strip()
    frame["destination"] = frame["destination"].astype("string").str.strip()
    frame["departures"] = pd.to_numeric(frame["departures"], errors="coerce").fillna(0)
    if "passengers" in frame.columns:
        frame["passengers"] = pd.to_numeric(frame["passengers"], errors="coerce").fillna(0)
    else:
        frame["passengers"] = 0.0
    before = len(frame)
    valid = (
        frame["origin"].notna()
        & frame["destination"].notna()
        & (frame["origin"] != "")
        & (frame["destination"] != "")
        & (frame["origin"] != frame["destination"])
        & (frame["departures"] > 0)
        & (frame["passengers"] > 0)
    )
    keep = ["origin", "destination", "departures", "passengers"]
    for optional in ("distance", "YEAR", "MONTH", "year", "month"):
        if optional in frame.columns and optional not in keep:
            keep.append(optional)
    clean = frame.loc[valid, keep].copy()
    clean["airport_a"] = clean[["origin", "destination"]].min(axis=1)
    clean["airport_b"] = clean[["origin", "destination"]].max(axis=1)
    edges = (
        clean.groupby(["airport_a", "airport_b"], as_index=False)
        .agg(weight=("departures", "sum"), passengers=("passengers", "sum"))
        .sort_values("weight", ascending=False)
    )
    node_a = edges.rename(columns={"airport_a": "airport"})[["airport", "weight", "passengers"]]
    node_b = edges.rename(columns={"airport_b": "airport"})[["airport", "weight", "passengers"]]
    nodes = pd.concat([node_a, node_b]).groupby("airport", as_index=False)[["weight", "passengers"]].sum()
    degree_rows = pd.concat([
        edges[["airport_a"]].rename(columns={"airport_a": "airport"}),
        edges[["airport_b"]].rename(columns={"airport_b": "airport"}),
    ])
    nodes["degree"] = degree_rows.groupby("airport").size().reindex(nodes["airport"]).fillna(0).astype(int).to_numpy()
    summary = {
        "input_rows": int(before),
        "retained_rows": int(len(clean)),
        "removed_rows": int(before - len(clean)),
        "nodes": int(len(nodes)),
        "edges": int(len(edges)),
        "total_departures": float(edges["weight"].sum()),
        "total_passengers": float(edges["passengers"].sum()),
    }
    return clean, edges, nodes.sort_values("weight", ascending=False), summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, default=Path("data"))
    parser.add_argument("--year", type=int, default=2025)
    args = parser.parse_args()
    clean, edges, nodes, summary = prepare(read_tables(args.input_dir))
    output = args.input_dir / "processed"
    output.mkdir(exist_ok=True)
    clean.to_csv(output / f"cleaned_segments_{args.year}.csv", index=False)
    edges.to_csv(output / f"airport_edges_{args.year}.csv", index=False)
    nodes.to_csv(output / f"airport_nodes_{args.year}.csv", index=False)
    (output / f"dataset_summary_{args.year}.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
