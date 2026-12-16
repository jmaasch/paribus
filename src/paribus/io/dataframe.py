"""Tabular outcome conversion."""

from collections.abc import Iterable

from pandas import DataFrame

from ..model import Outcome


def outcomes_to_dataframe(outcomes: Iterable[Outcome]) -> DataFrame:
    """Return a DataFrame with one row per outcome and one column per variable.

    Rows follow the input iteration order, which is unspecified for sets.
    Columns follow the first outcome's variable order, and values in each
    row are aligned by variable name. Empty input produces an empty DataFrame
    with no columns.

    Raises
    ------
    ValueError
        If the outcomes assign different sets of variables.
    """
    iterator = iter(outcomes)
    first = next(iterator, None)
    if first is None:
        return DataFrame()

    columns = first.variables
    variables = set(columns)
    rows = [first.values]
    for outcome in iterator:
        assignment = dict(zip(outcome.variables, outcome.values))
        if assignment.keys() != variables:
            raise ValueError("all outcomes must assign the same variables")
        rows.append(tuple(assignment[variable] for variable in columns))

    return DataFrame(rows, columns=columns)
