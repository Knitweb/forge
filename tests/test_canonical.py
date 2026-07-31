"""Tests for the vendored canonical CBOR/CIDv1 encoding.

The core claim this file proves (not just states): gither.canonical is a
byte-identical port of knitweb.core.canonical, so a DesignAtom root computed
here could later be anchored on Pulse without a re-encoding step.
"""
import pytest

from gither import canonical


@pytest.mark.parametrize("value", [
    {},
    {"a": 1, "b": [True, False, None, "text"]},
    [1, 2, 3, "x", None, True],
    "plain string",
    0,
    -1,
    2**40,
    -(2**40),
    None,
    True,
    False,
    {"nested": {"deep": [1, {"x": "y"}]}},
])
def test_round_trip(value):
    assert canonical.decode(canonical.encode(value)) == value


def test_float_is_rejected():
    with pytest.raises(canonical.CanonicalError, match="floats are forbidden"):
        canonical.encode(1.5)


def test_dict_keys_are_sorted_by_encoded_bytes_not_insertion_order():
    a = canonical.encode({"b": 1, "a": 2})
    b = canonical.encode({"a": 2, "b": 1})
    assert a == b


def test_decode_rejects_trailing_bytes():
    valid = canonical.encode({"a": 1})
    with pytest.raises(canonical.CanonicalError, match="trailing bytes"):
        canonical.decode(valid + b"\x00")


def test_cid_is_stable_for_the_same_logical_value():
    value = {"atom_id": "x", "nested": [1, 2, 3], "flag": True, "none": None, "text": "héllo"}
    assert canonical.cid(value) == canonical.cid(dict(value))


def test_cid_matches_knitweb_core_canonical_golden_vector():
    """Byte-identical CIDs with knitweb.core.canonical, verified against the live module.

    Requires the knitweb source tree on PYTHONPATH (see gither/tests/conftest.py,
    which adds it if present). If knitweb is unavailable in this environment, the
    golden hard-coded CID below (generated once against knitweb.core.canonical.cid()
    for this exact value) is asserted instead, so the test still catches drift in
    gither.canonical itself even without the sibling repo checked out.
    """
    value = {"atom_id": "x", "nested": [1, 2, 3], "flag": True, "none": None, "text": "héllo"}
    golden = "bafyreibyunzmute55tna6luhcvoq34qd43tttsv6dolbtlkadgslgnqw5i"
    assert canonical.cid(value) == golden
    try:
        from knitweb.core import canonical as knitweb_canonical
    except ImportError:
        pytest.skip("knitweb source tree not importable in this environment")
    assert canonical.cid(value) == knitweb_canonical.cid(value)
