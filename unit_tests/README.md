# Unit tests for paribus

The suite contains 54 tests in five Python scripts. It uses the standard
library's unittest discovery. After installing paribus, run this command from
the repository root. The Agg backend lets the plotting test run without a display.

```bash
MPLBACKEND=Agg python -m unittest discover -s unit_tests -v
```

## JSON and JSON Lines

[test_json.py](test_json.py) contains nine tests. They check sampled and
incomplete networks, parent order, standalone tables, Unicode, integer pairs,
metadata, model type checks, analysis results, graphs, seeded configurations,
large counts, invalid documents, and interrupted and lazy streams. Install
`python -m pip install -e ".[validation]"` to include the JSON Schema check.

## GenCPnet counting, sampling, and output

[test_cpnets.py](test_cpnets.py) contains nine tests.

- Compare labeled DAG counts and complete CP-net counts with known small
  values. Check a 70-variable edgeless DAG and the count of ternary CP-nets
  whose variables have no parents.
- Enumerate all possible directed edge sets for three variables. Keep the
  acyclic ones with indegree at most one and use them to independently verify
  the bounded DAG and CP-net counts.
- Check that fractional incompleteness weights produce the expected counts
  without truncating the probability to zero.
- Check that singleton domains produce a single CP-net with no edges and that
  sampling two distinct outcomes raises an error.
- Repeat seeded generation of incomplete ternary CP-nets and compare the XML.
  Check acyclicity, indegree bounds, agreement between the graph and CPT
  parents, complete rankings in specified rows, and cases with missing rows.
  Verify that each declared parent can affect its child's CPT.
- Sample with an incompleteness probability just below one. Check that the
  seeded sample has dependencies and that each dependent variable has one
  specified row.
- Check that sampled rankings are permutations of a 25-value domain. For
  sampled outcome pairs, check each requested positive Hamming distance and
  verify that unconstrained pairs still differ.
- Exercise the CLI in a temporary directory. Check quiet counting output,
  generated file counts and names, the CRISNER XML elements, the referenced
  CP-net filename, and the distance between query outcomes. Confirm that a
  second run refuses to overwrite existing XML.
- Check hierarchical edge direction, draw with NetworkX and the Matplotlib
  wrapper, and save a nonempty PNG.

## Shared model and API boundaries

[test_model.py](test_model.py) contains nineteen tests.

- Infer domains and variable order when domains are omitted or set to None.
- Check that inferred domains still validate later rankings and parent values.
- Require explicit domains for a variable with an empty CPT.
- Check that explicit domains catch values omitted from every ranking, and
  reject an explicitly empty domain mapping.
- Mutate the input dictionaries and a derived NetworkX graph after creating a
  CP-net. Check that the model keeps its original data and that direct CPT
  mutation is rejected.
- Check validation of cycles, out-of-domain parent assignments, malformed
  rankings, and out-of-domain outcome values.
- Construct an outcome in declared variable order, check that the XML
  preserves its variable conditions and preferences, and verify that random
  generation returns the shared model. Check the legacy class alias and
  conversion of a sampled query into an outcome and CRISNER XML.
- Check that the builder, two-way comparison, optimal-set search, and ordering
  layers raise the documented placeholder errors. Earlier versions of this
  test also checked the dominance and linear-extension placeholders. Their
  implemented behavior is now covered by the analysis tests.
- Convert outcome sets to DataFrames, checking variable-name alignment across
  different variable orders, empty input, and rejection of mismatched variables.
- Generate random CPTs across seeds and verify sample sizes, retained parent
  order, complete local rankings, independent defaults, and isolation from the
  global random state.
- Check exact sample sizes, including zero, and complete tables when keeping
  all variables. Reject invalid sample sizes and types.
- Check the numerical population order for each city type, ties, built-in
  travel labels, and sampling without the city-type parent.
- Check space and underscore aliases for custom and default parent mappings
  and reject conflicting declarations.

## Forward sweep

[test_forward_sweep.py](test_forward_sweep.py) contains five tests.

- Declare a child before its parents and give it a parent order different from
  the declaration order. Check that the sweep uses the correct CPT key and
  returns values in the network's declared variable order.
- Fix evidence that includes a locally disfavored value. Check that the sweep
  preserves it and leaves the caller's evidence mapping intact.
- Enumerate all completions of a fixed assignment in a small CP-net. Build an
  independent improving-flip graph and check that the sweep's result is
  reachable from every other completion.
- Reject evidence for an unknown variable or a value outside its domain.
- Reject incomplete CPTs, including a missing row that the chosen evidence
  keeps off the sweep path.

## Dominance and consistent ranking

[test_preference_analysis.py](test_preference_analysis.py) contains twelve tests.

- Check the full improving-flip witness for the travel CP-net. Verify
  indeterminate results when the search budget runs out, negative results for
  reverse and equal-outcome queries, and rejection of negative limits.
- Verify that a missing CPT row blocks the corresponding flip and that ranking
  requires complete CPTs.
- Check that both algorithms normalize outcome variable order and reject
  out-of-domain values. Verify the compatibility aliases for dominance and
  linear extensions.
- Check that ranking respects the input order of eligible incomparable
  candidates. Exercise iterable input and an empty candidate set.
- Enumerate outcomes of three seeded binary and ternary CP-nets. Compare every
  directional dominance answer with reachability in an independently built
  improving-flip graph. Check that the ranking contains all candidates,
  preserves every dominance relation, and starts with the forward-sweep optimum.

- Check the exact outcome and pair counts without enumeration, including quiet
  mode, formatted totals, and a network with only one possible outcome.
- Enumerate every assignment in a small incomplete CP-net and confirm ranking
  still requires complete CPTs.
- Check that different shuffled orders can reorder incomparable outcomes while
  preserving dominance.
- Check the neighboring outcome counts below and above the 10,000-pair limit.
  Both enumeration modes warn and stop before allocating outcomes above the limit.
- Check that lazy enumeration uses the CPT for each parent context and orders
  every improving edge consistently, with the forward-sweep optimum first.
- Take two results from a network with 1,100 binary variables without
  materializing its outcome space.
- Check that lazy enumeration rejects incomplete CPTs before yielding.

## Additional verification performed

[check_exhaustive_analysis.py](check_exhaustive_analysis.py) preserves the
expanded check used after implementing dominance and ranking. It compares
9,670 directional queries against exhaustive graphs for 15 seeded CP-nets,
including incomplete networks. For complete networks it also checks that the
ranking puts each dominating outcome before every outcome it dominates.

```bash
python unit_tests/check_exhaustive_analysis.py
```

Other checks were run separately from the suite. The GenCPnet port was compared
with the C++ executable for 140 exact counts and for the names and schema of
48 XML files. The paribus package reorganization was checked by comparing
seeded XML output byte for byte across four configurations. Wheel installation
and the command-line entry points were smoke-tested. The
[forward sweep](../tutorials/forward_sweep.ipynb) and
[dominance and ranking](../tutorials/dominance_and_rank.ipynb) notebooks were
executed in a Jupyter kernel.
