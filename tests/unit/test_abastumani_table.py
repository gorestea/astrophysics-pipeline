"""Tests for Abastumani photometric table parsing."""

from __future__ import annotations

from pathlib import Path

from abastumani_pipeline.adapters.abastumani_table import AbastumaniPhotometryLoader


def test_parse_abastumani_csv(tmp_path: Path) -> None:
    path = tmp_path / "mrk421_r.csv"
    path.write_text(
        "MJD,Magnitude_R,Mag_Err,Seeing,Airmass\n"
        "58000.1,13.20,0.03,1.5,1.2\n"
        "58001.1,13.05,0.02,1.7,1.3\n"
        "58002.1,12.80,0.04,2.0,1.4\n",
        encoding="utf-8",
    )
    series = AbastumaniPhotometryLoader(path=path, target_name="Mrk 421").load()
    assert len(series) == 3
    assert series.unit == "mag"
    assert series.label == "Mrk 421"
    assert series.meta["filter"] == "R"
