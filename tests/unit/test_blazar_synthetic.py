"""Tests for Kanobili blazar synthetic generator."""

from __future__ import annotations

from abastumani_pipeline.adapters.blazar_synthetic import KanobiliBlazarSyntheticLoader


def test_kanobili_generator_is_deterministic() -> None:
    a, _ = KanobiliBlazarSyntheticLoader(seed=421).load_pair()
    b, _ = KanobiliBlazarSyntheticLoader(seed=421).load_pair()
    assert (a.time_mjd == b.time_mjd).all()
    assert (a.values == b.values).all()
    assert len(a) > 50
