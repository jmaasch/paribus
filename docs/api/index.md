# API reference

The tables list the implemented public interfaces. Signatures and descriptions are generated from the installed package.

## CP-net model

```{eval-rst}
.. autosummary::
   :toctree: generated/

   paribus.CPNet
   paribus.Outcome
   paribus.DominanceQuery
```

## Builders

```{eval-rst}
.. autosummary::
   :toctree: generated/

   paribus.builder.generate_random_cpts
   paribus.builder.PreferenceStatement
```

## Analysis

```{eval-rst}
.. autosummary::
   :toctree: generated/

   paribus.analysis.count_enumerate_outcomes
   paribus.analysis.enumerate_outcomes
   paribus.analysis.enumerate_outcomes_lazy
   paribus.analysis.forward_sweep
   paribus.analysis.get_dominance
   paribus.analysis.get_rank
   paribus.analysis.dominance.DominanceResult
   paribus.analysis.dominance.DominanceStatus
```

## GenCPnet generation and counts

```{eval-rst}
.. autosummary::
   :toctree: generated/

   paribus.gencpnet.CPNetGenerator
   paribus.gencpnet.generate_cpnet
   paribus.gencpnet.generate_dag
   paribus.gencpnet.generate_outcome_pair
   paribus.gencpnet.count_cpnets
   paribus.gencpnet.count_dags
```

## JSON and JSON Lines

The {doc}`JSON tutorial <../tutorials/json>` covers each format and the
{doc}`version 1 schemas <schemas>` are available for download.

```{toctree}
:hidden:

schemas
```

```{eval-rst}
.. autosummary::
   :toctree: generated/

   paribus.io.CPT
   paribus.io.to_dict
   paribus.io.from_dict
   paribus.io.to_json
   paribus.io.from_json
   paribus.io.write_json
   paribus.io.read_json
   paribus.io.write_cpt_json
   paribus.io.write_jsonl
   paribus.io.read_jsonl
   paribus.io.json_schema
   paribus.io.validate_json
```

## Data conversion, XML, and plotting

```{eval-rst}
.. autosummary::
   :toctree: generated/

   paribus.io.outcomes_to_dataframe
   paribus.io.preference_xml
   paribus.io.query_xml
   paribus.io.write_preference_xml
   paribus.io.write_query_xml
   paribus.plot.dependency_layout
   paribus.plot.draw_cpnet
```
