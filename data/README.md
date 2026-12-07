# Dataset

## Recommended source

Download the monthly **BTS T-100 Domestic Segment (All Carriers)** files for
January through December 2025 from [TranStats](https://www.transtats.bts.gov/).
Place the 2025 files in `data/2025/` and any 2026 files in `data/2026/`.
The raw files are intentionally not committed to the repository.

This dataset is the best match for the project because each record represents a
reported nonstop domestic flight segment summarized by month, carrier,
aircraft type, and service class. It provides `ORIGIN`, `DEST`, and
`DEPARTURES_PERFORMED`, which map directly to the proposed network. It also
contains `PASSENGERS` and `DISTANCE` for optional sensitivity analyses.

## Primary graph definition

The preprocessing script creates an undirected weighted graph:

- node: an airport identified by BTS airport ID/code;
- edge: at least one performed passenger segment between two different airports;
- edge weight: total `DEPARTURES_PERFORMED` in both directions across all months,
  carriers, aircraft types, and service classes;
- primary inclusion rule: `DEPARTURES_PERFORMED > 0` and `PASSENGERS > 0`.

The passenger filter keeps cargo-only or otherwise non-passenger records out of
the airport network. The cleaned segment files retain passengers as a second
weight for sensitivity analysis.

## Download and run

After placing the 12 monthly files in `data/2025/`, run:

```bash
python src/prepare_t100.py --input-dir data/2025 --year 2025
```

Outputs are written to `data/2025/processed/`:

- `airport_edges_2025.csv`: undirected weighted edge list;
- `airport_nodes_2025.csv`: airport-level departure strength, passenger total,
  and degree;
- `cleaned_segments_2025.csv`: filtered segment-level records with only fields
  relevant to the network analysis;
- `dataset_summary_2025.json`: counts and filtering summary.

For the partial 2026 validation network, put the available monthly files in
`data/2026/` and run:

```bash
python src/prepare_t100.py --input-dir data/2026 --year 2026
```

The script accepts `.csv`, `.csv.gz`, and `.zip` files and identifies columns
using common BTS names. If the downloaded export uses different names, update
the alias map near the top of the script rather than changing the analysis.

## Recommended time scope

Use 2025 as the primary study year because it is a complete calendar year.
You may also download the available 2026 months and build a separate
January-August 2026 validation network. Do not combine 2025 with partial 2026
data in the primary network: doing so would make the weights represent 20
months and would confound year-to-year changes with seasonal coverage.

The recommended comparison is:

- Primary network: January-December 2025.
- Temporal validation: January-August 2026, using the same preprocessing and
  graph definitions.
- Report comparison: node/edge counts, top-airport rank correlations,
  community similarity, and whether removal-strategy conclusions persist.

If a BTS export contains duplicate monthly rows after download, keep the
records and let the aggregation combine them; do not deduplicate by route alone
because carrier, aircraft type, and service class are meaningful source
dimensions before aggregation.
