"""Streamlit front end for FiniteLab."""

import json

import pandas as pd
import streamlit as st

from finitelab import MAX_CARRIER_SIZE, SUBGROUP_ORDER_LIMIT, Analysis, CayleyTable
from finitelab.core import TableValidationError, analyze, validate_labels
from finitelab.presets import (
    cyclic_group,
    dihedral_group,
    klein_four_group,
    nonassociative_magma,
    nongroup_monoid,
    symmetric_group_3,
)

PRESETS = {
    "Klein four-group": klein_four_group,
    "Symmetric group S₃": symmetric_group_3,
    "Nonassociative magma": nonassociative_magma,
    "Boolean conjunction monoid": nongroup_monoid,
}
CYCLIC = "Cyclic group Zₙ"
DIHEDRAL = "Dihedral group Dₙ"
CUSTOM = "Custom table"
ROW_HEADER = "row_label"


def _grid_label(label: str) -> str:
    # Quoting these labels keeps blank and control characters visible and the mapping one-to-one.
    if label and label.isprintable() and label == label.strip() and not label.startswith('"'):
        return label
    return json.dumps(label)


def _table_frame(labels: tuple[str, ...], rows: tuple[tuple[str, ...], ...]) -> pd.DataFrame:
    columns = [ROW_HEADER, *(f"column_{i}" for i in range(len(labels)))]
    return pd.DataFrame(
        [
            (_grid_label(label), *map(_grid_label, row))
            for label, row in zip(labels, rows, strict=True)
        ],
        columns=columns,
    )


def _custom_table() -> CayleyTable:
    st.subheader("Edit the operation")
    raw_labels = st.text_area(
        "Carrier labels (JSON array)",
        value='["e", "a"]',
        height=75,
        help="Use unique strings in row and column order. Changing the labels resets the grid.",
        key="carrier_labels",
    )
    try:
        parsed = json.loads(raw_labels)
    except (ValueError, RecursionError):
        raise TableValidationError("Enter a valid JSON array of strings for the carrier.") from None
    if not isinstance(parsed, list):
        raise TableValidationError("Enter a JSON array of strings for the carrier.")
    labels = validate_labels(parsed)
    tokens = {_grid_label(label): label for label in labels}
    st.caption(
        "Double-click a cell to choose the product of its row and column. "
        "Some labels appear in JSON quotes to make their characters visible."
    )
    edited = st.data_editor(
        _table_frame(labels, tuple((label,) * len(labels) for label in labels)),
        column_config={
            ROW_HEADER: st.column_config.TextColumn("Row × column", disabled=True, pinned=True),
            **{
                f"column_{i}": st.column_config.SelectboxColumn(token, options=list(tokens))
                for i, token in enumerate(tokens)
            },
        },
        hide_index=True,
        num_rows="fixed",
        width="stretch",
        key=f"grid:{json.dumps(labels)}",
    )
    products = tuple(
        tuple(tokens.get(value) if isinstance(value, str) else None for value in row)
        for row in edited.drop(columns=[ROW_HEADER]).itertuples(index=False, name=None)
    )
    return CayleyTable(labels, products)


def _show_properties(result: Analysis) -> None:
    identity = repr(result.identity) if result.identity is not None else "None"
    properties = {
        "Associative": result.associative,
        "Commutative": result.commutative,
        "Latin square": result.latin_square,
        "Every element has a two-sided inverse": result.has_two_sided_inverses,
    }
    rows = [(name, "Yes" if status else "No") for name, status in properties.items()]
    rows.insert(2, ("Two-sided identity", identity))
    st.dataframe(
        pd.DataFrame(rows, columns=["Property", "Result"]), hide_index=True, width="stretch"
    )

    if (witness := result.associativity_witness) is not None:
        st.markdown("**Associativity counterexample**")
        a, b, c = repr(witness.a), repr(witness.b), repr(witness.c)
        st.text(f"({a} × {b}) × {c} = {witness.left!r}\n{a} × ({b} × {c}) = {witness.right!r}")
    if (witness := result.commutativity_witness) is not None:
        st.markdown("**Commutativity counterexample**")
        st.text(
            f"{witness.a!r} × {witness.b!r} = {witness.left!r}\n"
            f"{witness.b!r} × {witness.a!r} = {witness.right!r}"
        )


def _show_group(result: Analysis) -> None:
    group = result.group
    assert group is not None
    left, right = st.columns(2)
    with left:
        st.markdown("**Element orders**")
        orders = [(_grid_label(label), order) for label, order in group.element_orders]
        st.dataframe(pd.DataFrame(orders, columns=["Element", "Order"]), hide_index=True)
    with right:
        st.markdown(f"**Center · {len(group.center)} elements**")
        st.text("{" + ", ".join(map(repr, group.center)) + "}")
    if group.subgroups is None:
        st.info(f"Subgroup enumeration skipped. The order limit is {SUBGROUP_ORDER_LIMIT}.")
    else:
        st.markdown(f"**Subgroups · {len(group.subgroups)} total**")
        subgroups = [(len(h), "{" + ", ".join(map(repr, h)) + "}") for h in group.subgroups]
        st.dataframe(pd.DataFrame(subgroups, columns=["Order", "Members"]), hide_index=True)


def _show_result(result: Analysis) -> None:
    table = result.cayley_table
    heading, download = st.columns([3, 1])
    heading.subheader(f"Analysis · order {table.order}")
    download.download_button(
        "Download JSON",
        data=result.to_json(),
        file_name="finitelab-report.json",
        mime="application/json",
        on_click="ignore",
    )
    st.markdown("**Classification**")
    st.text(" · ".join(name.capitalize() for name in result.classifications))
    tabs = ["Cayley table", "Properties"]
    if result.group is not None:
        tabs.append("Group invariants")
    panels = st.tabs(tabs)
    with panels[0]:
        st.dataframe(
            _table_frame(table.labels, table.table),
            column_config={
                ROW_HEADER: st.column_config.TextColumn("Row × column", pinned=True),
                **{f"column_{i}": _grid_label(label) for i, label in enumerate(table.labels)},
            },
            hide_index=True,
            width="stretch",
        )
    with panels[1]:
        _show_properties(result)
    if result.group is not None:
        with panels[2]:
            _show_group(result)


def main() -> None:
    st.set_page_config(page_title="FiniteLab", layout="wide")
    st.title("FiniteLab")
    st.caption("Exact analysis of finite operations from Cayley tables")
    with st.sidebar:
        st.header("Structure")
        selected = st.selectbox("Preset or custom input", (CYCLIC, DIHEDRAL, *PRESETS, CUSTOM))
        if selected == CYCLIC:
            parameter = st.number_input("Group order n", 1, MAX_CARRIER_SIZE, 6)
        elif selected == DIHEDRAL:
            parameter = st.number_input("Rotation order n", 1, MAX_CARRIER_SIZE // 2, 4)
            st.caption(f"Dₙ has order 2n. This preset has order {2 * parameter}.")
        st.caption(f"Carrier size is limited to {MAX_CARRIER_SIZE} elements.")

    try:
        if selected == CUSTOM:
            table = _custom_table()
        elif selected == CYCLIC:
            table = cyclic_group(parameter)
        elif selected == DIHEDRAL:
            table = dihedral_group(parameter)
        else:
            table = PRESETS[selected]()
    except TableValidationError as error:
        st.session_state.pop("last_analysis", None)
        st.error(str(error))
        st.button("Analyze", type="primary", disabled=True)
        return

    source, previous = st.session_state.get("last_analysis", (None, None))
    if previous is not None and (source != selected or previous.cayley_table != table):
        st.session_state.pop("last_analysis", None)
        previous = None
    if st.button("Analyze", type="primary"):
        previous = analyze(table)
        st.session_state.last_analysis = (selected, previous)
    if previous is not None:
        _show_result(previous)
    else:
        st.info("Select Analyze to check the operation and generate a report.")


if __name__ == "__main__":
    main()
