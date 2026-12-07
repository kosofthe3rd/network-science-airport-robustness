"""Create readable static images of the airport networks."""

from __future__ import annotations

import argparse
import math
import random
from pathlib import Path

import networkx as nx
import pandas as pd
from PIL import Image, ImageDraw, ImageFont


def community_layout(graph: nx.Graph, communities: pd.Series) -> dict[str, tuple[float, float]]:
    """Place communities around a circle and airports around their community center."""
    rng = random.Random(42)
    groups = {}
    for node in graph.nodes():
        groups.setdefault(int(communities.loc[node]), []).append(node)
    ordered = sorted(groups.items(), key=lambda item: (-len(item[1]), item[0]))
    positions = {}
    for index, (_, members) in enumerate(ordered):
        center_angle = 2 * math.pi * index / max(1, len(ordered))
        center_x, center_y = 1.8 * math.cos(center_angle), 1.8 * math.sin(center_angle)
        radius = 0.12 + 0.55 * math.sqrt(len(members) / max(1, len(graph)))
        for member_index, node in enumerate(sorted(members)):
            angle = 2 * math.pi * member_index / max(1, len(members))
            jitter_x = rng.uniform(-0.035, 0.035)
            jitter_y = rng.uniform(-0.035, 0.035)
            positions[node] = (
                center_x + radius * math.cos(angle) + jitter_x,
                center_y + radius * math.sin(angle) + jitter_y,
            )
    return positions


def plot_year(year: int, data_dir: Path) -> Path:
    processed = data_dir / str(year) / "processed"
    graph = nx.read_graphml(processed / "network" / f"airport_network_largest_component_{year}.graphml")
    graph = nx.Graph(graph)
    rankings = pd.read_csv(processed / "analysis" / f"centrality_communities_{year}.csv")
    rankings["airport"] = rankings["airport"].astype(str)
    lookup = rankings.set_index("airport")
    graph = graph.subgraph(set(graph.nodes()) & set(lookup.index)).copy()

    positions = community_layout(graph, lookup.loc[list(graph.nodes()), "community"])
    strength = lookup.loc[list(graph.nodes()), "strength"]
    communities = lookup.loc[list(graph.nodes()), "community"]
    node_sizes = 8 + 42 * (strength / strength.max()).pow(0.55)

    width, height = 1800, 1400
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image, "RGBA")
    min_x = min(x for x, _ in positions.values())
    max_x = max(x for x, _ in positions.values())
    min_y = min(y for _, y in positions.values())
    max_y = max(y for _, y in positions.values())
    def pixel(point):
        x, y = point
        px = 80 + (x - min_x) / max(1e-9, max_x - min_x) * (width - 160)
        py = 115 + (max_y - y) / max(1e-9, max_y - min_y) * (height - 190)
        return int(px), int(py)
    pixel_positions = {node: pixel(point) for node, point in positions.items()}
    for left, right in graph.edges():
        draw.line([pixel_positions[left], pixel_positions[right]], fill=(102, 112, 133, 22), width=1)
    palette = [
        (31, 119, 180), (255, 127, 14), (44, 160, 44), (214, 39, 40),
        (148, 103, 189), (140, 86, 75), (227, 119, 194), (127, 127, 127),
        (188, 189, 34), (23, 190, 207), (174, 199, 232), (255, 187, 120),
        (152, 223, 138), (255, 152, 150), (197, 176, 213), (196, 156, 148),
        (247, 182, 210), (199, 199, 199), (219, 219, 141), (158, 218, 229),
    ]
    for airport in graph.nodes():
        x, y = pixel_positions[airport]
        radius = max(2, int(2 + 12 * float(strength.loc[airport] / strength.max()) ** 0.55))
        color = palette[int(communities.loc[airport]) % len(palette)]
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=color + (220,), outline=(255, 255, 255, 180), width=1)
    top = lookup.sort_values("strength", ascending=False).head(15)
    font = ImageFont.load_default()
    for airport, row in top.iterrows():
        if airport in pixel_positions:
            x, y = pixel_positions[airport]
            draw.text((x + 5, y - 10), airport, fill=(16, 24, 40, 255), font=font)
    draw.text((80, 28), f"U.S. Domestic Passenger Airport Network ({year})", fill=(16, 24, 40, 255), font=font)
    draw.text((80, 48), "Largest connected component | node size = departure strength | color = Louvain community", fill=(71, 84, 103, 255), font=font)
    draw.text((80, height - 48), "Nodes are BTS airport IDs; labels show the 15 highest-departure airports.", fill=(71, 84, 103, 255), font=font)
    output = processed / "network" / f"airport_network_{year}.png"
    image.save(output)
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--years", nargs="+", type=int, default=[2025, 2026])
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    args = parser.parse_args()
    for year in args.years:
        print(plot_year(year, args.data_dir))


if __name__ == "__main__":
    main()
