# FiniteLab

FiniteLab 0.1.0 analyzes finite binary operations exactly from their Cayley tables. Use the dependency-free Python library or the optional Streamlit application.

## Installation and usage

Use Python 3.12 or newer. From the repository root, run these commands to install and launch the app.

```console
python -m pip install ".[app]"
finitelab
```

Choose a preset or **Custom table** in the sidebar. For a custom operation, enter the carrier as a JSON array of unique strings, then double-click grid cells to choose their products. Each cell contains the product of its row label and column label, in that order. Labels preserve whitespace and case. Click **Analyze** to compute the results and enable the JSON download. Changing the operation clears the prior result.

Install just the library with `python -m pip install .`. The table accepts sequences of labels and rows and preserves the given order.

```python
from finitelab import CayleyTable, analyze
from finitelab.presets import cyclic_group

custom = CayleyTable(["e", "x"], [["e", "x"], ["x", "e"]])
assert analyze(custom).identity == "e"

result = analyze(cyclic_group(6))
assert result.group is not None
assert result.group.subgroups == (("0",), ("0", "3"), ("0", "2", "4"), result.cayley_table.labels)
assert dict(result.group.element_orders)["1"] == 6
print(result.to_json())
```

## Mathematical definitions

Every accepted table defines a **magma**, a nonempty carrier with a closed binary operation. The following classifications can overlap.

| Classification | Requirement |
| --- | --- |
| Semigroup | Associative, so `(a * b) * c = a * (b * c)` for every triple. |
| Monoid | Semigroup with a two-sided identity `e`, so `e * a = a * e = a` for every element. |
| Quasigroup | Latin square, with every label appearing once in each row and column. |
| Loop | Quasigroup with a two-sided identity. |
| Group | Monoid in which each `a` has some `b` with `a * b = b * a = e`. |
| Abelian group | Group with `a * b = b * a` for every pair. |

The inverse predicate is false when the table has no two-sided identity. Failed associativity and commutativity checks show the first counterexample in carrier order and the two resulting products. In a group, the order of an element is its least positive power yielding the identity. The center consists of elements that commute with every group element.

Presets include `Z_n` under addition modulo `n`, the Klein four-group, `S_3`, a two-element nonassociative magma, and the Boolean conjunction monoid. `D_n` has order `2n` and uses `r^n = s^2 = e` and `s r s = r^-1`, with elements listed as rotations `r^i` followed by reflections `r^i s`. In `S_3`, a label such as `231` lists the images of `1`, `2`, and `3`, and the right-hand permutation is applied first.

## Complexity and limits

The library and app accept carriers of size 1–64. Validation and table storage take O(n²) for a carrier of size `n`, treating label lookups as constant time. Associativity takes O(n³) in the worst case. The other predicates, element orders, and center each take at most O(n²).

For groups of order at most 16, enumeration starts at the trivial subgroup and repeatedly closes each discovered subgroup under multiplication by its elements and one additional element. Every subgroup can be reached by adding its generators one at a time. With `s` subgroups, enumeration uses at most O(s n³) time and O(s n) additional space. Larger groups still receive element orders and a center, and the app and JSON report mark subgroup enumeration as skipped.

Reports use schema version 1. For identical ordered input, the JSON is identical. Python exposes `element_orders` as an immutable tuple of `(label, order)` pairs in carrier order. The JSON report uses an object that maps labels to orders. Subgroups are sorted by size and then by their member positions. FiniteLab analyzes one supplied operation at a time and does not identify structures up to isomorphism.

## Development

```console
python -m pip install ".[app,dev]"
python -m pytest
python -m ruff check .
python -m ruff format --check .
python -m pip check
```

Distributed under the MIT License.
