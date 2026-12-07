# Interpreting Network Science Results for the Airport Graph

This section defines what the network measures mean in the airport context and
how to interpret changes caused by alternative algorithms.

## What a community means in this project

An airport community is a group of airports that are more strongly or more
densely connected to one another than expected relative to the rest of the
network. In practical terms, a community may represent a regional travel
system, an airline-centered operating structure, or a set of airports linked by
many frequent routes. It should not automatically be called a geographic
region: geography is one possible explanation, not the definition of a
community.

Community detection is descriptive. It does not prove that passengers travel
only within a community, that airports coordinate with one another, or that a
community is an official airline hub system. The result depends on the graph
definition, edge weights, algorithm, and resolution parameters.

## Why use Louvain?

The Louvain algorithm is a useful primary method because it maximizes modularity
through a fast two-stage procedure: it first moves airports between communities
to improve modularity, then aggregates the communities into super-nodes and
repeats. It works well for a network with several hundred airports and
thousands of weighted routes, and it can use route frequency as edge weight.

For this project, a high-modularity Louvain partition suggests that the annual
network can be separated into groups with relatively dense internal flight
activity and comparatively weaker connections between groups. Modularity is a
summary of how much more internal connectivity exists than would be expected
under the algorithm's null model. It is not a percentage of airports that are
correctly classified.

Louvain has limitations. It can produce different partitions because of random
initialization, it has a resolution limit that can hide small communities, and
the highest-modularity partition is not necessarily the only meaningful one.
Therefore, the report should record the random seed, modularity value, community
sizes, and geographic composition, and should repeat the algorithm with several
seeds.

## What changes when another community algorithm is used?

Different algorithms answer related but non-identical questions:

| Method | Main interpretation | Useful comparison |
| --- | --- | --- |
| Louvain | Communities that improve weighted modularity | Primary scalable baseline |
| Leiden | Similar modularity objective, but generally improves local connectivity and partition quality | Preferred robustness check for Louvain |
| Label propagation | Groups formed by local agreement between neighboring airports | Fast, but more variable and less stable |
| Spectral clustering | Groups separated by large-scale structure in the graph spectrum | Useful when the number of communities is specified |
| Infomap | Groups that trap a random walk for a long time | Captures movement/flow structure rather than only density |

In an airport network, Louvain or Leiden may identify geographically dense
regional systems. Infomap may instead emphasize airports connected by likely
travel flow, especially when route-frequency weights are used. Spectral
clustering may produce a different partition because it is driven by global
cut structure. These differences are not necessarily errors; they show that
"community" has multiple valid operational meanings.

The report should use Louvain as the primary result and compare it with Leiden
as a sensitivity analysis. Compare partitions using adjusted Rand index or
normalized mutual information, report whether the major communities are stable,
and explain any airports whose assignments change. If the partition changes
substantially, conclusions should be stated as broad structural patterns rather
than exact community memberships.

## Interpreting airport centralities

Centrality is not one universal definition of importance. Each measure answers a
different question:

| Measure | Airport interpretation | Likely finding |
| --- | --- | --- |
| Degree | Number of distinct directly connected airports | Breadth of direct connectivity |
| Strength / weighted degree | Total performed departures on incident routes | Operational volume or service intensity |
| Betweenness | Fraction of shortest airport-to-airport paths passing through an airport | Brokerage or transfer dependence between other airports |
| Closeness | How few flight legs separate an airport from other reachable airports | Network-wide accessibility |
| Eigenvector centrality | Connection to other highly connected airports | Embeddedness in the influential core |
| PageRank | Importance based on incoming connections, with influence passed through the network | Recursive network prominence |
| k-core number | Highest shell in which an airport belongs after repeatedly removing low-degree nodes | Membership in a densely interconnected core |

### Betweenness in particular

High betweenness means that an airport lies on many shortest topological routes
between other airports. Removing such an airport may force alternative paths,
increase the number of flight legs, or split the network. A high-betweenness
airport is therefore a structural broker, not necessarily the airport with the
most passengers or departures.

The interpretation depends on the path definition. In the primary analysis,
each route has length one, so betweenness measures transfer structure in terms
of the number of flight legs. If routes are weighted by frequency, the weight
must first be converted into a cost, such as `1 / departures` or a calibrated
travel-cost function. Raw departures cannot be passed directly as a shortest
path length because that would make high-volume routes appear longer.

Betweenness also has important caveats: it can be inflated by bridge-like
airports, it is sensitive to disconnected components, and ties among many
shortest paths distribute credit across airports. The report should state that
it measures structural brokerage under the chosen path model, not actual
passenger transfer counts.

## How centrality choice changes the final result

The airport ranked first depends on the meaning of importance:

- Degree favors airports with many destinations.
- Strength favors airports with high route volume, even if their destinations
  are concentrated.
- Betweenness favors airports that connect otherwise separate parts of the
  network, including some medium-sized airports.
- Closeness favors airports with short paths to many reachable airports.
- Eigenvector centrality favors airports connected to other major airports.
- k-core favors airports embedded in a mutually connected core.

Consequently, removal experiments based on different rankings will produce
different failure curves. A degree attack tests vulnerability to removing
high-connectivity hubs; a betweenness attack tests vulnerability to removing
brokers; a strength attack tests vulnerability to removing high-volume
airports. None is universally the correct attack strategy.

The recommended final analysis is to report all three primary rankings—degree,
strength, and betweenness—and compare them with Spearman rank correlations and
top-k overlap. Then run sequential removals for degree and betweenness, keeping
the existing static-versus-dynamic distinction. Closeness, eigenvector, or
k-core can be included as secondary sensitivity analyses if time permits.

## Recommended report language

The report should avoid saying that one algorithm discovers the true airport
communities or that one centrality identifies the objectively most important
airport. A defensible interpretation is:

> Under the chosen graph definition, path model, and community objective,
> these airports or groups are structurally prominent. Their operational
> criticality is supported only to the extent that removing them produces the
> measured connectivity or path-length damage.

This distinction keeps the project focused on structural vulnerability, which
is consistent with the proposal, and avoids claiming to predict actual delays,
passenger behavior, or airline responses.
