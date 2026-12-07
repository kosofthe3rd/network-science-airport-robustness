"""Create focused airport-network images emphasizing removal-critical airports."""

from __future__ import annotations

import argparse
import math
import random
from pathlib import Path

import networkx as nx
import pandas as pd
from PIL import Image, ImageDraw, ImageFont


def community_layout(graph: nx.Graph, communities: pd.Series) -> dict[str, tuple[float, float]]:
    rng = random.Random(42)
    groups = {}
    for node in graph.nodes():
        groups.setdefault(int(communities.loc[node]), []).append(node)
    ordered = sorted(groups.items(), key=lambda item: (-len(item[1]), item[0]))
    positions = {}
    for index, (_, members) in enumerate(ordered):
        angle = 2 * math.pi * index / max(1, len(ordered))
        cx, cy = 1.8 * math.cos(angle), 1.8 * math.sin(angle)
        radius = 0.12 + 0.55 * math.sqrt(len(members) / max(1, len(graph)))
        for member_index, node in enumerate(sorted(members)):
            local_angle = 2 * math.pi * member_index / max(1, len(members))
            positions[node] = (
                cx + radius * math.cos(local_angle) + rng.uniform(-0.035, 0.035),
                cy + radius * math.sin(local_angle) + rng.uniform(-0.035, 0.035),
            )
    return positions


def plot_year(year: int, data_dir: Path, top_n: int) -> Path:
    processed = data_dir / str(year) / "processed"
    graph = nx.read_graphml(processed / "network" / f"airport_network_largest_component_{year}.graphml")
    graph = nx.Graph(graph)
    centrality_path = processed / "analysis" / f"centrality_communities_labeled_{year}.csv"
    critical_path = processed / "robustness" / f"critical_airports_labeled_{year}.csv"
    centrality = pd.read_csv(centrality_path if centrality_path.exists() else processed / "analysis" / f"centrality_communities_{year}.csv")
    removals = pd.read_csv(critical_path if critical_path.exists() else processed / "robustness" / f"individual_removals_{year}.csv")
    centrality["airport"] = centrality["airport"].astype(str)
    removals["airport"] = removals["airport"].astype(str)
    table = centrality.merge(removals, on="airport", how="inner", suffixes=("", "_removal"))
    table = table.sort_values("largest_component_loss", ascending=False).reset_index(drop=True)
    table["criticality_rank"] = table.index + 1
    table.to_csv(processed / "robustness" / f"critical_airports_{year}.csv", index=False)

    top_volume = set(table.nlargest(top_n, "strength")["airport"])
    top_critical = set(table.head(25)["airport"])
    selected = top_volume | top_critical
    graph = graph.subgraph(selected).copy()
    lookup = table.set_index("airport")
    positions = community_layout(graph, lookup["community"])
    strength = lookup.loc[list(graph.nodes()), "strength"]
    communities = lookup.loc[list(graph.nodes()), "community"]
    max_strength = max(strength)

    width, height = 1800, 1400
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image, "RGBA")
    min_x = min(x for x, _ in positions.values())
    max_x = max(x for x, _ in positions.values())
    min_y = min(y for _, y in positions.values())
    max_y = max(y for _, y in positions.values())

    def pixel(point):
        x, y = point
        return (
            int(80 + (x - min_x) / max(1e-9, max_x - min_x) * (width - 160)),
            int(115 + (max_y - y) / max(1e-9, max_y - min_y) * (height - 190)),
        )

    pixel_positions = {node: pixel(point) for node, point in positions.items()}
    for left, right in graph.edges():
        draw.line([pixel_positions[left], pixel_positions[right]], fill=(102, 112, 133, 30), width=1)

    palette = [
        (31, 119, 180), (255, 127, 14), (44, 160, 44), (148, 103, 189),
        (227, 119, 194), (127, 127, 127), (188, 189, 34), (23, 190, 207),
    ]
    critical_set = set(table.head(25)["airport"])
    for airport in graph.nodes():
        x, y = pixel_positions[airport]
        radius = max(3, int(3 + 15 * float(strength.loc[airport] / max_strength) ** 0.55))
        color = palette[int(communities.loc[airport]) % len(palette)]
        outline = (214, 39, 40, 255) if airport in critical_set else (255, 255, 255, 180)
        outline_width = 3 if airport in critical_set else 1
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=color + (220,), outline=outline, width=outline_width)

    font = ImageFont.load_default()
    for _, row in table.head(15).iterrows():
        airport = row["airport"]
        if airport in pixel_positions:
            x, y = pixel_positions[airport]
            label = str(row.get("airport_label", airport))
            if len(label) > 34:
                label = label[:31] + "..."
            draw.text((x + 6, y - 10), f"{label} (#{int(row['criticality_rank'])})", fill=(16, 24, 40, 255), font=font)
    draw.text((80, 28), f"Critical Airport View ({year})", fill=(16, 24, 40, 255), font=font)
    draw.text((80, 48), f"Top {top_n} by departure strength plus top 25 by single-airport removal damage", fill=(71, 84, 103, 255), font=font)
    draw.text((80, height - 70), "Node size = departure strength | color = Louvain community | red outline = top 25 removal-critical airports", fill=(71, 84, 103, 255), font=font)
    draw.text((80, height - 48), "Labels show criticality rank; criticality is ranked by largest-component loss after removing one airport.", fill=(71, 84, 103, 255), font=font)
    output = processed / "network" / f"critical_airport_network_{year}.png"
    image.save(output)
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--years", nargs="+", type=int, default=[2025, 2026])
    parser.add_argument("--top-n", type=int, default=200)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    args = parser.parse_args()
    for year in args.years:
        print(plot_year(year, args.data_dir, args.top_n))


if __name__ == "__main__":
    main()
