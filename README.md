# U.S. Airport Network Robustness

Network Science final project analyzing the structure and robustness of the U.S. domestic airport network using BTS T-100 Domestic Segment data.

## Research question

Which airports are structurally important to the U.S. domestic airport network, and how quickly does connectivity deteriorate when airports are removed?

The project compares 2025 (full year) with 2026 (January–August available in the downloaded source). Airports are nodes, nonstop airport pairs are undirected edges, and edge weights represent total performed departures. The primary analysis uses the largest connected component so that path-based network measures are interpretable.

## Included analysis

- Degree and weighted strength
- Betweenness, closeness, eigenvector centrality, and k-core position
- Louvain community detection and modularity
- Alternative removal strategies: random, static/dynamic degree, strength, and betweenness
- Individual airport-removal tests
- Largest-component size, reachable pairs, and robustness AUC
- Named airport labels rather than airport IDs in report tables and figures
- PNG network figures emphasizing airports whose removal causes the greatest connectivity loss

The report interpretation is in [`docs/network_science_interpretation.md`](docs/network_science_interpretation.md), and the project findings are summarized in [`docs/results_findings.md`](docs/results_findings.md).

## Repository layout

```text
data/
  README.md                         Data source and processing notes
  airport_labels.csv                BTS-derived airport ID labels
  2025/processed/                   Cleaned data, results, and figures
  2026/processed/                   Cleaned data, results, and figures
src/
  prepare_t100.py                   Clean and aggregate T-100 data
  analyze_network.py                Centrality and community analysis
  robustness.py                     Airport-removal experiments
  plot_network.py                   Network PNG renderer
  plot_critical_network.py          Critical-airport PNG renderer
docs/                                Report-ready interpretation and findings
```

Large raw T-100 CSV downloads and the original proposal PDF are intentionally excluded from this public repository. The official download instructions and field definitions are documented in [`data/README.md`](data/README.md).

## Reproduce the analysis

From the repository root:

```bash
python3 src/prepare_t100.py --year 2025
python3 src/prepare_t100.py --year 2026
python3 src/analyze_network.py --year 2025
python3 src/analyze_network.py --year 2026
python3 src/robustness.py --year 2025
python3 src/robustness.py --year 2026
python3 src/plot_network.py --year 2025
python3 src/plot_network.py --year 2026
python3 src/plot_critical_network.py --year 2025
python3 src/plot_critical_network.py --year 2026
```

The scripts require Python 3 with pandas, numpy, networkx, and Pillow. The robustness script uses a sampled approximation for expensive betweenness-based sequential attacks; this is documented in its output and should be stated as a computational limitation in the final report.

## Main result

Betweenness-targeted removal damages connectivity fastest because it identifies airports that bridge otherwise separate parts of the network. Degree and strength identify major hubs and produce similar results, but they can miss smaller bridge airports. This is why the project reports multiple centralities and removal strategies rather than treating one ranking as definitive.

The results also show that the most structurally important airport is not always the airport with the most traffic. Some smaller regional or seaplane airports appear critical because they connect otherwise weakly attached subnetworks; those cases should be interpreted carefully and checked for data or seasonal effects.

## Data source

U.S. Bureau of Transportation Statistics, T-100 Domestic Segment (All Carriers), with airport labels from the BTS airport master table. See [`data/README.md`](data/README.md) for source links, time coverage, filtering rules, and reproducibility notes.
