"""Typer CLI entry point for the Abastumani time-series pipeline."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from abastumani_pipeline.adapters.config import AnalysisConfig, PipelineSettings
from abastumani_pipeline.adapters.export import TabularCatalogExporter
from abastumani_pipeline.adapters.local_table import LocalTableLoader
from abastumani_pipeline.adapters.plotting import MatplotlibFigureRenderer
from abastumani_pipeline.adapters.synthetic import SyntheticSeriesLoader, default_demo_loader
from abastumani_pipeline.services.pipeline import AnalysisPipeline

app = typer.Typer(
    name="abastumani-pipeline",
    help="Abastumani multi-mission astrophysical time-series pipeline.",
    add_completion=False,
    no_args_is_help=True,
)
console = Console()
logger = logging.getLogger("abastumani_pipeline")


def _configure_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(level=level, format="%(levelname)s %(name)s: %(message)s")


def _run_and_persist(
    *,
    settings: PipelineSettings,
    primary,
    secondary=None,
    output_dir: Path,
    figure_name: str,
) -> Path:
    pipeline = AnalysisPipeline.create(settings)
    result = pipeline.run(primary, secondary=secondary)

    output_dir.mkdir(parents=True, exist_ok=True)
    figure_path = MatplotlibFigureRenderer().render(result, output_dir / figure_name)
    exported = TabularCatalogExporter().export(result, output_dir)

    console.print(f"[green]Wrote figure:[/green] {figure_path}")
    for key, path in exported.items():
        console.print(f"[green]Wrote {key}:[/green] {path}")
    console.print(
        f"Events={len(result.events)} | "
        f"P_peak={result.periodogram.peak_period_days:.2f} d | "
        f"FAP={result.periodogram.false_alarm_probability:.2e}"
    )
    return figure_path


@app.command()
def demo(
    output_dir: Path = typer.Option(Path("outputs"), "--output-dir", "-o"),
    seed: int = typer.Option(42, help="RNG seed for the synthetic generator"),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Run an offline end-to-end demo on a deterministic synthetic series."""
    _configure_logging(verbose)
    analysis = AnalysisConfig(random_seed=seed, convert_mag_to_flux=False)
    settings = PipelineSettings(output_dir=str(output_dir), analysis=analysis)
    loader = default_demo_loader(analysis)
    primary, secondary = loader.load_pair()
    _run_and_persist(
        settings=settings,
        primary=primary,
        secondary=secondary,
        output_dir=output_dir,
        figure_name="demo_three_panel.png",
    )


@app.command()
def analyze(
    path: Path = typer.Argument(..., exists=True, readable=True, help="Local CSV/TXT table"),
    secondary: Optional[Path] = typer.Option(
        None, "--secondary", "-s", help="Optional second series for DCF"
    ),
    output_dir: Path = typer.Option(Path("outputs"), "--output-dir", "-o"),
    convert_mag_to_flux: bool = typer.Option(
        False, help="Convert magnitudes to mJy using Abastumani R zero-point"
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Analyze a user-provided local observation table."""
    _configure_logging(verbose)
    analysis = AnalysisConfig(convert_mag_to_flux=convert_mag_to_flux)
    settings = PipelineSettings(output_dir=str(output_dir), analysis=analysis)

    primary = LocalTableLoader(path=path).load()
    secondary_series = LocalTableLoader(path=secondary).load() if secondary else None
    _run_and_persist(
        settings=settings,
        primary=primary,
        secondary=secondary_series,
        output_dir=output_dir,
        figure_name=f"analyze_{path.stem}.png",
    )


@app.command()
def fetch(
    target: str = typer.Option("generic", help="Logical target name for shared-core fetch"),
    output_dir: Path = typer.Option(Path("outputs"), "--output-dir", "-o"),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Attempt remote fetch; on the shared core this falls back to synthetic data."""
    _configure_logging(verbose)
    console.print(
        f"[yellow]Shared-core fetch for '{target}' has no remote adapter; "
        "falling back to synthetic data.[/yellow]"
    )
    settings = PipelineSettings(output_dir=str(output_dir))
    loader = SyntheticSeriesLoader(seed=settings.analysis.random_seed, label=f"fetch-{target}")
    primary, secondary = loader.load_pair()
    cache_dir = output_dir / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_path = cache_dir / f"{target.replace(' ', '_')}_synthetic.csv"
    import pandas as pd

    pd.DataFrame(
        {
            "mjd": primary.time_mjd,
            "value": primary.values,
            "uncertainty": primary.uncertainties,
        }
    ).to_csv(cache_path, index=False)
    console.print(f"[green]Cached fallback series:[/green] {cache_path}")
    _run_and_persist(
        settings=settings,
        primary=primary,
        secondary=secondary,
        output_dir=output_dir,
        figure_name=f"fetch_{target.replace(' ', '_')}.png",
    )


if __name__ == "__main__":
    app()
