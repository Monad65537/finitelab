"""Validated Cayley tables and exact analysis of their operations."""

import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field

MAX_CARRIER_SIZE = 64
SUBGROUP_ORDER_LIMIT = 16


class TableValidationError(ValueError):
    """The carrier or operation table is malformed."""


def validate_labels(labels: Sequence[str]) -> tuple[str, ...]:
    """Validate the carrier and preserve its supplied order."""
    if not isinstance(labels, Sequence) or isinstance(labels, str | bytes | bytearray):
        raise TableValidationError("Carrier labels must be a sequence of strings.")
    if len(labels) == 0:
        raise TableValidationError("The carrier must contain at least one label.")
    if len(labels) > MAX_CARRIER_SIZE:
        raise TableValidationError(f"The carrier must contain at most {MAX_CARRIER_SIZE} labels.")
    carrier = tuple(labels)
    if not all(isinstance(label, str) for label in carrier):
        raise TableValidationError("Every carrier label must be a string.")
    if len(set(carrier)) != len(carrier):
        raise TableValidationError("Carrier labels must be unique.")
    return carrier


@dataclass(frozen=True, slots=True, init=False)
class CayleyTable:
    """An immutable table whose rows and columns follow the carrier order."""

    labels: tuple[str, ...]
    table: tuple[tuple[str, ...], ...]
    _indices: tuple[tuple[int, ...], ...] = field(repr=False, compare=False)

    def __init__(self, labels: Sequence[str], table: Sequence[Sequence[str]]) -> None:
        carrier = validate_labels(labels)
        size = len(carrier)
        if (
            not isinstance(table, Sequence)
            or isinstance(table, str | bytes | bytearray)
            or len(table) != size
        ):
            raise TableValidationError(f"The table must have exactly {size} rows.")

        positions = {label: index for index, label in enumerate(carrier)}
        rows = []
        index_rows = []
        for row_number, row in enumerate(table, start=1):
            if (
                not isinstance(row, Sequence)
                or isinstance(row, str | bytes | bytearray)
                or len(row) != size
            ):
                raise TableValidationError(f"Row {row_number} must have exactly {size} cells.")
            values = tuple(row)
            indices = []
            for column_number, value in enumerate(values, start=1):
                if not isinstance(value, str) or value not in positions:
                    raise TableValidationError(
                        f"Cell in row {row_number}, column {column_number} "
                        "must match a carrier label exactly."
                    )
                indices.append(positions[value])
            rows.append(values)
            index_rows.append(tuple(indices))

        object.__setattr__(self, "labels", carrier)
        object.__setattr__(self, "table", tuple(rows))
        object.__setattr__(self, "_indices", tuple(index_rows))

    @property
    def order(self) -> int:
        return len(self.labels)


@dataclass(frozen=True, slots=True)
class AssociativityWitness:
    a: str
    b: str
    c: str
    left: str  # (a * b) * c
    right: str  # a * (b * c)


@dataclass(frozen=True, slots=True)
class CommutativityWitness:
    a: str
    b: str
    left: str  # a * b
    right: str  # b * a


@dataclass(frozen=True, slots=True)
class GroupInvariants:
    element_orders: tuple[tuple[str, int], ...]
    center: tuple[str, ...]
    subgroups: tuple[tuple[str, ...], ...] | None

    @property
    def subgroup_enumeration(self) -> str:
        return "skipped" if self.subgroups is None else "complete"


@dataclass(frozen=True, slots=True)
class Analysis:
    cayley_table: CayleyTable
    classifications: tuple[str, ...]
    identity: str | None
    has_two_sided_inverses: bool
    latin_square: bool
    associativity_witness: AssociativityWitness | None
    commutativity_witness: CommutativityWitness | None
    group: GroupInvariants | None

    @property
    def associative(self) -> bool:
        return self.associativity_witness is None

    @property
    def commutative(self) -> bool:
        return self.commutativity_witness is None

    def to_json(self) -> str:
        """Return a deterministic, versioned report with a final newline."""
        group = None
        if self.group is not None:
            group = {
                "element_orders": dict(self.group.element_orders),
                "center": self.group.center,
                "subgroups": self.group.subgroups,
                "subgroup_enumeration": self.group.subgroup_enumeration,
                "subgroup_order_limit": SUBGROUP_ORDER_LIMIT,
            }
        report = {
            "schema_version": 1,
            "order": self.cayley_table.order,
            "labels": self.cayley_table.labels,
            "table": self.cayley_table.table,
            "classifications": self.classifications,
            "properties": {
                "associative": self.associative,
                "commutative": self.commutative,
                "identity": self.identity,
                "has_two_sided_inverses": self.has_two_sided_inverses,
                "latin_square": self.latin_square,
            },
            "witnesses": {
                "associativity": (
                    asdict(self.associativity_witness) if self.associativity_witness else None
                ),
                "commutativity": (
                    asdict(self.commutativity_witness) if self.commutativity_witness else None
                ),
            },
            "group": group,
        }
        return json.dumps(report, indent=2, allow_nan=False) + "\n"


def analyze(cayley_table: CayleyTable) -> Analysis:
    """Check the operation, assign all applicable classes, and compute group invariants."""
    labels = cayley_table.labels
    table = cayley_table._indices
    elements = range(cayley_table.order)
    associativity_witness = _associativity_witness(table, labels)
    commutativity_witness = _commutativity_witness(table, labels)
    identity = next(
        (e for e in elements if all(table[e][a] == table[a][e] == a for a in elements)),
        None,
    )
    inverses = identity is not None and all(
        any(table[a][b] == table[b][a] == identity for b in elements) for a in elements
    )
    latin = all(len(set(row)) == len(elements) for row in table) and all(
        len(set(column)) == len(elements) for column in zip(*table, strict=True)
    )

    associative = associativity_witness is None
    monoid = associative and identity is not None
    group = monoid and inverses
    classifications = tuple(
        name
        for name, applies in (
            ("magma", True),
            ("semigroup", associative),
            ("monoid", monoid),
            ("quasigroup", latin),
            ("loop", latin and identity is not None),
            ("group", group),
            ("abelian group", group and commutativity_witness is None),
        )
        if applies
    )
    return Analysis(
        cayley_table=cayley_table,
        classifications=classifications,
        identity=labels[identity] if identity is not None else None,
        has_two_sided_inverses=inverses,
        latin_square=latin,
        associativity_witness=associativity_witness,
        commutativity_witness=commutativity_witness,
        group=_group_invariants(table, labels, identity)
        if group and identity is not None
        else None,
    )


def _associativity_witness(
    table: tuple[tuple[int, ...], ...], labels: tuple[str, ...]
) -> AssociativityWitness | None:
    for a, row_a in enumerate(table):
        for b, row_b in enumerate(table):
            row_ab = table[row_a[b]]
            for c, bc in enumerate(row_b):
                left, right = row_ab[c], row_a[bc]
                if left != right:
                    return AssociativityWitness(
                        labels[a], labels[b], labels[c], labels[left], labels[right]
                    )
    return None


def _commutativity_witness(
    table: tuple[tuple[int, ...], ...], labels: tuple[str, ...]
) -> CommutativityWitness | None:
    for a, row in enumerate(table):
        for b in range(a + 1, len(table)):
            left, right = row[b], table[b][a]
            if left != right:
                return CommutativityWitness(labels[a], labels[b], labels[left], labels[right])
    return None


def _group_invariants(
    table: tuple[tuple[int, ...], ...], labels: tuple[str, ...], identity: int
) -> GroupInvariants:
    orders = []
    for a, label in enumerate(labels):
        power, order = a, 1
        while power != identity:
            power = table[power][a]
            order += 1
        orders.append((label, order))
    center = tuple(
        label
        for a, label in enumerate(labels)
        if all(table[a][b] == table[b][a] for b in range(len(table)))
    )
    subgroups = None
    if len(table) <= SUBGROUP_ORDER_LIMIT:
        subgroups = tuple(
            tuple(labels[a] for a in subgroup) for subgroup in _enumerate_subgroups(table, identity)
        )
    return GroupInvariants(tuple(orders), center, subgroups)


def _enumerate_subgroups(
    table: tuple[tuple[int, ...], ...], identity: int
) -> list[tuple[int, ...]]:
    trivial = frozenset({identity})
    discovered = {trivial}
    pending = [trivial]
    while pending:
        subgroup = pending.pop()
        for element in range(len(table)):
            if element in subgroup:
                continue
            generators = (*subgroup, element)
            # Positive words suffice in a finite group, since a power gives each inverse.
            reached = set(subgroup)
            frontier = list(subgroup)
            while frontier:
                row = table[frontier.pop()]
                for generator in generators:
                    product = row[generator]
                    if product not in reached:
                        reached.add(product)
                        frontier.append(product)
            extension = frozenset(reached)
            if extension not in discovered:
                discovered.add(extension)
                pending.append(extension)
    return sorted((tuple(sorted(group)) for group in discovered), key=lambda g: (len(g), g))
