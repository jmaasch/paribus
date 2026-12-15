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
