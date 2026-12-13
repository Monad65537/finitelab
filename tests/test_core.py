import json

import pytest

from finitelab import (
    MAX_CARRIER_SIZE,
    SUBGROUP_ORDER_LIMIT,
    AssociativityWitness,
    CayleyTable,
    CommutativityWitness,
    TableValidationError,
    analyze,
)
from finitelab.presets import (
    cyclic_group,
    dihedral_group,
    klein_four_group,
    nonassociative_magma,
    nongroup_monoid,
    symmetric_group_3,
)

ALL_CLASSES = ("magma", "semigroup", "monoid", "quasigroup", "loop", "group", "abelian group")


@pytest.mark.parametrize(
    ("labels", "table", "message"),
    [
        ([], [], "at least one"),
        ("ab", [["a", "b"], ["b", "a"]], "sequence of strings"),
        (["a", 2], [], "must be a string"),
        (["a", "a"], [], "must be unique"),
        (["a"], [], "exactly 1 rows"),
        (["a"], None, "exactly 1 rows"),
        (["a"], "a", "exactly 1 rows"),
        (["a"], [["a", "a"]], "exactly 1 cells"),
        (["a"], ["a"], "exactly 1 cells"),
        (["a"], [["A"]], "row 1, column 1"),
        (["a"], [[None]], "row 1, column 1"),
        (["a"], [[[]]], "row 1, column 1"),
    ],
)
def test_rejects_malformed_tables(labels, table, message):
    with pytest.raises(TableValidationError, match=message):
        CayleyTable(labels, table)


def test_copies_input_and_preserves_literal_labels():
    labels = ["", " **λ** "]
    rows = [["", " **λ** "], [" **λ** ", ""]]
    table = CayleyTable(labels, rows)
    labels[0] = "changed"
    rows[0][0] = "changed"
    analysis = analyze(table)
    assert table.labels == ("", " **λ** ")
    assert table.table[0] == table.labels
    assert analysis.identity == ""
    assert analysis.classifications == ALL_CLASSES


def test_nonassociative_magma_and_exact_witnesses():
    result = analyze(nonassociative_magma())
    assert result.classifications == ("magma",)
    assert not result.associative and not result.commutative
    assert result.associativity_witness == AssociativityWitness("a", "a", "a", "a", "b")
    assert result.commutativity_witness == CommutativityWitness("a", "b", "b", "a")
    assert result.identity is None
    assert not result.has_two_sided_inverses and not result.latin_square
    assert result.group is None


def test_nongroup_monoid():
    result = analyze(nongroup_monoid())
    assert result.classifications == ("magma", "semigroup", "monoid")
    assert result.associative and result.commutative
    assert result.associativity_witness is result.commutativity_witness is None
    assert result.identity == "1"
    assert not result.has_two_sided_inverses and not result.latin_square
    assert result.group is None


@pytest.mark.parametrize("use_left_operand", [True, False])
def test_one_sided_identities_do_not_make_a_monoid(use_left_operand):
    rows = (("a", "a"), ("b", "b")) if use_left_operand else (("a", "b"), ("a", "b"))
    result = analyze(CayleyTable(("a", "b"), rows))
    assert result.classifications == ("magma", "semigroup")
    assert result.identity is None
    assert not result.latin_square


def test_quasigroup_without_identity():
    labels = ("0", "1", "2")
    rows = tuple(tuple(labels[(a - b) % 3] for b in range(3)) for a in range(3))
    result = analyze(CayleyTable(labels, rows))
    assert result.classifications == ("magma", "quasigroup")
    assert result.latin_square and result.identity is None
    assert not result.has_two_sided_inverses


def test_nonassociative_loop_requires_matching_left_and_right_inverses():
    labels = tuple("01234")
    rows = tuple(map(tuple, ("01234", "10342", "23401", "34120", "42013")))
    result = analyze(CayleyTable(labels, rows))
    assert result.classifications == ("magma", "quasigroup", "loop")
    assert result.identity == "0"
    assert result.latin_square and not result.associative
    assert not result.has_two_sided_inverses


def test_cyclic_group_orders_center_and_all_four_subgroups():
    table = cyclic_group(6)
    result = analyze(table)
    assert result.classifications == ALL_CLASSES
    assert result.associative and result.commutative
    assert result.latin_square and result.has_two_sided_inverses
    assert result.identity == "0"
    assert result.group is not None
    assert dict(result.group.element_orders) == {"0": 1, "1": 6, "2": 3, "3": 2, "4": 3, "5": 6}
    assert result.group.center == table.labels
    assert result.group.subgroups == (("0",), ("0", "3"), ("0", "2", "4"), table.labels)


def test_klein_four_group_has_five_subgroups():
    result = analyze(klein_four_group())
    assert result.group is not None
    assert dict(result.group.element_orders) == {"e": 1, "a": 2, "b": 2, "c": 2}
    assert result.group.subgroups == (
        ("e",),
        ("e", "a"),
        ("e", "b"),
        ("e", "c"),
        ("e", "a", "b", "c"),
    )


def test_s3_has_six_subgroups_and_trivial_center():
    table = symmetric_group_3()
    result = analyze(table)
    assert result.classifications == ALL_CLASSES[:-1]
    assert not result.commutative
    assert result.group is not None
    assert result.group.center == ("123",)
    assert dict(result.group.element_orders) == {
        "123": 1,
        "132": 2,
        "213": 2,
        "231": 3,
        "312": 3,
        "321": 2,
    }
    assert result.group.subgroups == (
        ("123",),
        ("123", "132"),
        ("123", "213"),
        ("123", "321"),
        ("123", "231", "312"),
        table.labels,
    )
    # 132 composed with 213 applies 213 first, then 132.
    assert table.table[1][2] == "312"


def test_d4_center_has_order_two_and_convention_holds():
    table = dihedral_group(4)
    result = analyze(table)
    assert table.order == 8
    assert result.group is not None
    assert result.group.center == ("e", "r^2")
    assert dict(result.group.element_orders) == {
        "e": 1,
        "r^1": 4,
        "r^2": 2,
        "r^3": 4,
        "s": 2,
        "r^1s": 2,
        "r^2s": 2,
        "r^3s": 2,
    }
    assert table.table[4][1] == "r^3s"
    assert table.table[7][4] == "r^3"


@pytest.mark.parametrize("table", [cyclic_group(1), dihedral_group(1), dihedral_group(2)])
def test_small_preset_boundaries(table):
    assert analyze(table).classifications == ALL_CLASSES


def test_inclusive_subgroup_order_limit_and_explicit_skip():
    at_limit = analyze(cyclic_group(SUBGROUP_ORDER_LIMIT)).group
    assert at_limit is not None and at_limit.subgroups is not None
    assert at_limit.subgroup_enumeration == "complete"
    assert tuple(map(len, at_limit.subgroups)) == (1, 2, 4, 8, 16)

    larger = analyze(cyclic_group(SUBGROUP_ORDER_LIMIT + 1))
    assert larger.group is not None
    assert larger.group.subgroups is None and larger.group.subgroup_enumeration == "skipped"
    assert larger.group.center == larger.cayley_table.labels
    report = json.loads(larger.to_json())
    assert report["group"]["subgroup_enumeration"] == "skipped"
    assert report["group"]["subgroup_order_limit"] == SUBGROUP_ORDER_LIMIT
    assert report["group"]["subgroups"] is None


def test_subgroup_generation_covers_noncyclic_subgroups_at_the_limit():
    labels = tuple(str(i) for i in range(16))
    rows = tuple(tuple(labels[a ^ b] for b in range(16)) for a in range(16))
    group = analyze(CayleyTable(labels, rows)).group
    assert group is not None and group.subgroups is not None
    assert [
        sum(len(subgroup) == size for subgroup in group.subgroups) for size in (1, 2, 4, 8, 16)
    ] == [
        1,
        15,
        35,
        15,
        1,
    ]
    assert len(set(group.subgroups)) == 67
    for subgroup in group.subgroups:
        members = set(map(int, subgroup))
        assert 0 in members
        assert all(a ^ b in members for a in members for b in members)


def test_carrier_limit_precedes_table_validation():
    labels = [str(n) for n in range(MAX_CARRIER_SIZE + 1)]
    with pytest.raises(TableValidationError, match=f"at most {MAX_CARRIER_SIZE}"):
        CayleyTable(labels, [])
    result = analyze(cyclic_group(MAX_CARRIER_SIZE))
    assert result.cayley_table.order == MAX_CARRIER_SIZE
    assert result.group is not None
    assert dict(result.group.element_orders)["1"] == MAX_CARRIER_SIZE


@pytest.mark.parametrize(
    ("constructor", "value"),
    [
        (cyclic_group, 0),
        (cyclic_group, 65),
        (cyclic_group, True),
        (dihedral_group, 33),
        (dihedral_group, 1.5),
    ],
)
def test_invalid_preset_parameters(constructor, value):
    with pytest.raises(ValueError, match="n must be an integer"):
        constructor(value)


def test_report_is_deterministic_and_preserves_carrier_order_and_text():
    labels = (" λ ", "<b>", "_index", "**x**")
    original = klein_four_group()
    rename = dict(zip(original.labels, labels, strict=True))
    rows = tuple(tuple(rename[label] for label in row) for row in original.table)
    report = analyze(CayleyTable(labels, rows)).to_json()
    assert report == analyze(CayleyTable(list(labels), list(map(list, rows)))).to_json()
    assert report.endswith("\n")
    decoded = json.loads(report)
    assert decoded["schema_version"] == 1
    assert decoded["labels"] == list(labels)
    assert decoded["table"] == list(map(list, rows))
    expected_orders = list(zip(labels, (1, 2, 2, 2), strict=True))
    assert list(decoded["group"]["element_orders"].items()) == expected_orders
    assert decoded["group"]["subgroups"][1:4] == [[labels[0], label] for label in labels[1:]]
    assert decoded["witnesses"] == {"associativity": None, "commutativity": None}


def test_group_invariants_and_analysis_are_immutable_and_hashable():
    result = analyze(cyclic_group(3))
    group = result.group
    assert group is not None
    assert group.element_orders == (("0", 1), ("1", 3), ("2", 3))
    with pytest.raises(TypeError):
        group.element_orders[0] = ("0", 2)
    with pytest.raises(TypeError):
        group.element_orders[0][1] = 2
    equivalent = analyze(cyclic_group(3))
    assert hash(result) == hash(equivalent)
    assert hash(group) == hash(equivalent.group)
    assert json.loads(result.to_json())["group"]["element_orders"] == {"0": 1, "1": 3, "2": 3}


def test_report_includes_witnesses_for_failed_properties():
    decoded = json.loads(analyze(nonassociative_magma()).to_json())
    assert decoded["group"] is None
    assert decoded["witnesses"]["associativity"] == {
        "a": "a",
        "b": "a",
        "c": "a",
        "left": "a",
        "right": "b",
    }
    assert decoded["witnesses"]["commutativity"] == {"a": "a", "b": "b", "left": "b", "right": "a"}
