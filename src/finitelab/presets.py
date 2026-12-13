"""Construct standard groups and small examples from exact multiplication rules."""

from itertools import permutations

from finitelab.core import MAX_CARRIER_SIZE, CayleyTable


def _validate_parameter(n: int, maximum: int) -> None:
    if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= maximum:
        raise ValueError(f"n must be an integer between 1 and {maximum}.")


def cyclic_group(n: int) -> CayleyTable:
    """Return Z_n, with addition modulo n."""
    _validate_parameter(n, MAX_CARRIER_SIZE)
    labels = tuple(str(a) for a in range(n))
    return CayleyTable(
        labels, tuple(tuple(labels[(a + b) % n] for b in range(n)) for a in range(n))
    )


def dihedral_group(n: int) -> CayleyTable:
    """Return D_n of order 2n, with elements r^i s^j and s r s = r^-1."""
    _validate_parameter(n, MAX_CARRIER_SIZE // 2)
    elements = tuple((i, j) for j in range(2) for i in range(n))
    labels = ("e", *(f"r^{i}" for i in range(1, n)), "s", *(f"r^{i}s" for i in range(1, n)))
    names = dict(zip(elements, labels, strict=True))
    table = tuple(
        tuple(names[((i + (k if j == 0 else -k)) % n, j ^ ell)] for k, ell in elements)
        for i, j in elements
    )
    return CayleyTable(labels, table)


def klein_four_group() -> CayleyTable:
    """Return the direct product Z_2 × Z_2."""
    labels = ("e", "a", "b", "c")
    return CayleyTable(labels, tuple(tuple(labels[a ^ b] for b in range(4)) for a in range(4)))


def symmetric_group_3() -> CayleyTable:
    """Return S_3 in one-line notation, with the right permutation applied first."""
    elements = tuple(permutations(range(3)))
    labels = tuple("".join(str(i + 1) for i in permutation) for permutation in elements)
    names = dict(zip(elements, labels, strict=True))
    table = tuple(
        tuple(names[tuple(left[i] for i in right)] for right in elements) for left in elements
    )
    return CayleyTable(labels, table)


def nonassociative_magma() -> CayleyTable:
    """Return a two-element magma where each product flips its left operand."""
    return CayleyTable(("a", "b"), (("b", "b"), ("a", "a")))


def nongroup_monoid() -> CayleyTable:
    """Return the monoid of Boolean values under conjunction."""
    return CayleyTable(("0", "1"), (("0", "0"), ("0", "1")))
