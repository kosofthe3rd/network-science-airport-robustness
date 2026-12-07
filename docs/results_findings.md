# Results and Findings

## Study networks

The project uses cleaned BTS T-100 Domestic Segment passenger records. A record
was retained only when the origin and destination were valid and different,
performed departures were positive, and passengers were positive. Routes were
then aggregated across months and directions into an undirected weighted graph.

| Study period | Airports | Routes | Connected components | Largest component |
| --- | ---: | ---: | ---: | ---: |
| 2025, January-December | 1,268 | 14,492 | 7 | 1,255 airports, 98.97% |
| 2026, January-August | 1,227 | 12,882 | 4 | 1,221 airports, 99.51% |

The robustness experiments use the largest connected component, consistent with
the proposal. The 2026 network is a partial-year validation network and should
not be interpreted as a complete-year comparison with 2025.

## Community structure

Weighted Louvain community detection identified 17 communities in 2025 and 15
communities in 2026. Modularity was approximately 0.323 in 2025 and 0.320 in
2026. These values indicate meaningful internal route concentration, but they
do not imply that airports belong to objectively true or exclusively geographic
regions.

Communities should be interpreted as groups of airports with relatively dense
internal flight connectivity under the selected graph definition and modularity
objective. They may reflect regional geography, airline operating structure, or
travel-flow patterns. Leiden should be added as a future sensitivity check to
test whether the major communities are stable under another algorithm.

## Centrality findings

The analysis calculated degree, weighted strength, betweenness, closeness,
eigenvector centrality, and k-core number. The main rank correlations were:

| Relationship | 2025 | 2026 |
| --- | ---: | ---: |
| Degree-strength | 0.817 | 0.810 |
| Degree-betweenness | 0.879 | 0.865 |
| Strength-betweenness | 0.704 | 0.653 |

Degree and betweenness are strongly related, but strength and betweenness are
less closely aligned. This supports the project hypothesis that airports with
the largest flight volumes are not necessarily the airports with the greatest
structural brokerage or removal impact.

In this project, betweenness measures how often an airport lies on shortest
paths measured in flight legs. It represents structural brokerage, not actual
passenger transfers, travel delays, or airline dependence.

## Individual airport removal

Each airport in the largest component was removed separately from the original
network. The resulting damage was measured using largest-component loss,
reachable-pair loss, and the number of connected components.

The most critical airports were not identical across years. Important examples
include:

### 2025

- Trident Basin Seaplane Base, Kodiak Island, Alaska: highest single-airport
  largest-component loss, approximately 2.07%.
- Coffman Cove Seaplane Base, Alaska: second-highest single-airport impact,
  approximately 1.35%.
- Denver International, Colorado: highest-impact major hub, approximately
  0.88% largest-component loss.
- Teterboro Airport, New Jersey: approximately 0.72% largest-component loss.

### 2026, January-August

- Denver International, Colorado: highest single-airport largest-component
  loss, approximately 1.23%.
- Trident Basin Seaplane Base, Kodiak Island, Alaska: approximately 1.06% loss.
- Van Nuys Airport and Hawthorne Municipal Airport, California: approximately
  0.66% loss each.
- Fairbanks International Airport, Alaska: approximately 0.57% loss and high
  betweenness.

The presence of smaller regional or seaplane airports near the top of the
criticality ranking is not necessarily an error. It suggests that some airports
serve as bridges for otherwise weakly connected regional subnetworks. These
findings should be checked against the airport lookup and interpreted as
structural effects rather than evidence of high passenger volume.

## Sequential removal experiments

The first robustness experiments removed up to 2% of the largest-component
airports using seven strategies:

- Random removal.
- Static and dynamic degree removal.
- Static and dynamic strength removal.
- Static and dynamic betweenness removal.

The area under the largest-component curve was used as a summary measure. A
lower area indicates faster connectivity loss.

| Strategy | 2025 AUC | 2026 AUC |
| --- | ---: | ---: |
| Dynamic betweenness | 0.0154 | 0.0156 |
| Static betweenness | 0.0186 | 0.0186 |
| Dynamic degree | 0.0192 | 0.0189 |
| Static degree | 0.0192 | 0.0189 |
| Dynamic strength | 0.0194 | 0.0191 |
| Static strength | 0.0194 | 0.0191 |
| Random | 0.0197 | 0.0195 |

The early robustness results indicate that targeted removal of structurally
central airports is more damaging than random removal. Dynamic betweenness is
the most damaging strategy in both periods, suggesting that recalculating
structural brokerage after each removal identifies vulnerable bridge airports
more effectively than repeatedly removing the largest-volume hubs.

This result directly qualifies the phrase "major hub failure." Removing major
hubs is damaging, especially under degree and strength attacks, but the network
can be more sensitive to strategically positioned connector airports than to
the airports with the most departures.

## Limitations and reporting cautions

- 2025 is a complete calendar year; 2026 covers January-August only.
- The graph represents operated passenger connectivity, not passenger
  itineraries, delays, cancellations, airline responses, or capacity.
- Path length is measured in flight legs, not travel time.
- The first sequential robustness run covers the first 2% of removals.
- Dynamic betweenness uses a sampled approximation for computational
  feasibility.
- The current sequential curves emphasize component and reachable-pair damage;
  path-length and global-efficiency changes should be added for selected
  checkpoints before final submission.
- Numeric BTS airport IDs were replaced in report tables and figures with BTS
  city/state/airport-name labels.

## Main conclusion

The U.S. domestic airport network is highly connected at the annual aggregate
level, but its vulnerability is not explained by hub size alone. Large hubs
matter because they provide many routes and high service volume. However, some
smaller airports occupy structurally important bridge positions, and their
removal can fragment regional subnetworks. The most defensible conclusion is
therefore that airport criticality is multidimensional: degree, strength,
betweenness, community position, and measured removal damage capture different
forms of importance.
