# CP-net concepts

A **conditional preference network**, or CP-net, represents qualitative preferences over variables. Each variable has a domain and a conditional preference table. A dependency arrow identifies a parent whose value can affect the preference over the child's values. Local preferences hold *ceteris paribus*, with all other variables fixed.

A **conditional preference table** (CPT) gives a preference order for each assignment of the variable's parents. Roots use an unconditional row. The package supports acyclic networks, strict local rankings, and missing rows in incomplete networks.

![Travel example showing arrival preferences, conditional hotel preferences, and their induced outcome graph.](figures/cpnet-travel.png)

In the travel example, morning arrival is preferred to night arrival. With a morning arrival, downtown is the preferred hotel. With a night arrival, the airport hotel is preferred.

The **induced preference graph** has one vertex per complete outcome. An edge points toward an outcome that improves one variable using its CPT while keeping the remaining variables fixed. A directed path witnesses dominance.

## How the algorithms differ

| Task | Algorithm and assumptions |
| --- | --- |
| Choose the best outcome | **Forward sweep** visits parents before children, fixes any evidence, and uses the first entry of each remaining variable's CPT row. It requires complete tables and strict rankings. |
| Decide whether an outcome dominates another | **Improving-flip search** explores reachable outcomes, with suffix fixing to prune branches. Missing rows supply no flips. General dominance testing can be expensive even on acyclic networks, so the search accepts an expansion limit. |
| Order a given set of outcomes | **Paired ordering queries** establish constraints between candidates, followed by topological sorting. Ranking requires complete tables and produces a total order consistent with dominance. A higher position alone does not establish dominance. |

The analysis algorithms follow *CP-nets: A Tool for Representing and Reasoning with Conditional Ceteris Paribus Preference Statements*, Boutilier et al. (2004), sections 3.1, 4.1, 4.2, and 5.1. [Journal of Artificial Intelligence Research](https://doi.org/10.1613/jair.1234)

The random generator and exact counts follow *Generating CP-Nets Uniformly at Random*, Allen et al. (2016). [AAAI paper](https://doi.org/10.1609/AAAI.V30I1.10115)
