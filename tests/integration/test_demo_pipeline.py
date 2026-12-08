"""Integration test for the offline demo path."""

from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from abastumani_pipeline.adapters.blazar_synthetic import KanobiliBlazarSyntheticLoader
from abastumani_pipeline.adapters.config import AnalysisConfig, PipelineSettings
from abastumani_pipeline.adapters.export import TabularCatalogExporter
from abastumani_pipeline.adapters.plotting import MatplotlibFigureRenderer
from abastumani_pipeline.cli import app
from abastumani_pipeline.services.pipeline import AnalysisPipeline


def test_pipeline_run_writes_artifacts(tmp_path: Path) -> None:
    analysis = AnalysisConfig(convert_mag_to_flux=True, random_seed=421)
    settings = PipelineSettings(output_dir=str(tmp_path), analysis=analysis)
    primary, secondary = KanobiliBlazarSyntheticLoader(seed=421).load_pair()
    result = AnalysisPipeline.create(settings).run(primary, secondary=secondary)

    figure = MatplotlibFigureRenderer().render(result, tmp_path / "demo.png")
    exported = TabularCatalogExporter().export(result, tmp_path)

    assert figure.exists()
    assert exported["activity_catalog_csv"].exists()
    assert exported["cleaned_series_csv"].exists()
    assert result.periodogram.peak_period_days > 0
    assert result.cross_correlation is not None


def test_cli_demo(tmp_path: Path) -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["demo", "--output-dir", str(tmp_path), "--seed", "7"])
    assert result.exit_code == 0, result.output
    assert (tmp_path / "demo_mrk421_three_panel.png").exists()
    assert (tmp_path / "activity_catalog.csv").exists()
