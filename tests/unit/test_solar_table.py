"""Tests for solar local table parsing."""

from __future__ import annotations

from pathlib import Path

from abastumani_pipeline.adapters.solar_table import SolarSeriesLoader


def test_parse_solar_csv(tmp_path: Path) -> None:
    path = tmp_path / "aia.csv"
    path.write_text(
        "mjd,intensity,uncertainty\n"
        "58000.0,100.0,0.5\n"
        "58000.01,101.5,0.6\n"
        "58000.02,99.2,0.4\n",
        encoding="utf-8",
    )
    series = SolarSeriesLoader(path=path, label="AIA-171").load()
    assert len(series) == 3
    assert series.unit == "DN/s"
    assert series.meta["domain"] == "solar"
