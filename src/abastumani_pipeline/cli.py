"""Typer CLI entry point for the Abastumani solar time-series pipeline."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from abastumani_pipeline.adapters.config import AnalysisConfig, PipelineSettings
from abastumani_pipeline.adapters.export import TabularCatalogExporter
from abastumani_pipeline.adapters.plotting import MatplotlibFigureRenderer
from abastumani_pipeline.adapters.remote_solar import SolarRemoteLoader
from abastumani_pipeline.adapters.solar_synthetic import SolarOscillationSyntheticLoader
from abastumani_pipeline.adapters.solar_table import SolarSeriesLoader
from abastumani_pipeline.services.pipeline import AnalysisPipeline

app = typer.Typer(
    name="abastumani-pipeline",
    help=(
        "Abastumani solar time-series pipeline "
        "(Zaqarashvili branch: QPO search, Lomb-Scargle, DCF)."
    ),
    add_completion=False,
    no_args_is_help=True,
)
console = Console()
logger = logging.getLogger("abastumani_pipeline")


def _configure_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(level=level, format="%(levelname)s %(name)s: %(message)s")


def _solar_analysis_config(**overrides: object) -> AnalysisConfig:
    """Defaults tuned for short-period solar oscillations (minutes to days)."""
    base: dict[str, object] = {
        "convert_mag_to_flux": False,
        # Keep the lag window inside one QPO cycle to avoid period aliases.
        "dcf_min_lag_days": -12.0 / (24.0 * 60.0),
        "dcf_max_lag_days": 12.0 / (24.0 * 60.0),
        "dcf_lag_step_days": 0.5 / (24.0 * 60.0),
        "dcf_bin_width_days": 1.5 / (24.0 * 60.0),
        "lomb_samples_per_peak": 12,
        "bayesian_ncp_prior": 2.5,
        # Search window ~4-60 minutes for coronal QPO demos.
        "lomb_min_period_days": 4.0 / (24.0 * 60.0),
        "lomb_max_period_days": 60.0 / (24.0 * 60.0),
    }
    base.update(overrides)
    return AnalysisConfig(**base)  # type: ignore[arg-type]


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
    dcf_msg = "n/a"
    if result.cross_correlation is not None:
        lag_min = result.cross_correlation.lag_at_max * 24.0 * 60.0
        dcf_msg = f"{lag_min:.2f} min"
    console.print(
        f"Events={len(result.events)} | "
        f"P_peak={result.periodogram.peak_period_days * 24.0 * 60.0:.2f} min | "
        f"FAP={result.periodogram.false_alarm_probability:.2e} | "
        f"DCF lag~{dcf_msg}"
    )
    return figure_path


@app.command()
def demo(
    output_dir: Path = typer.Option(Path("outputs"), "--output-dir", "-o"),
    seed: int = typer.Option(1711, help="RNG seed for the solar synthetic generator"),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Offline dual-channel solar QPO demo with Lomb-Scargle and DCF."""
    _configure_logging(verbose)
    analysis = _solar_analysis_config(random_seed=seed)
    settings = PipelineSettings(output_dir=str(output_dir), analysis=analysis)
    primary, secondary = SolarOscillationSyntheticLoader(seed=seed).load_pair()
    _run_and_persist(
        settings=settings,
        primary=primary,
        secondary=secondary,
        output_dir=output_dir,
        figure_name="demo_solar_three_panel.png",
    )


@app.command()
def analyze(
    path: Path = typer.Argument(..., exists=True, readable=True, help="Solar CSV/TXT table"),
    secondary: Optional[Path] = typer.Option(
        None, "--secondary", "-s", help="Second channel/height for DCF"
    ),
    output_dir: Path = typer.Option(Path("outputs"), "--output-dir", "-o"),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Analyze a local solar intensity/velocity table."""
    _configure_logging(verbose)
    analysis = _solar_analysis_config()
    settings = PipelineSettings(output_dir=str(output_dir), analysis=analysis)
    primary = SolarSeriesLoader(path=path).load()
    secondary_series = SolarSeriesLoader(path=secondary).load() if secondary is not None else None
    _run_and_persist(
        settings=settings,
        primary=primary,
        secondary=secondary_series,
        output_dir=output_dir,
        figure_name=f"analyze_{path.stem}.png",
    )


@app.command()
def fetch(
    target: str = typer.Option("SDO/AIA", help="Solar data target label"),
    source: str = typer.Option("auto", help="Remote backend: auto | sdo | synthetic"),
    output_dir: Path = typer.Option(Path("outputs"), "--output-dir", "-o"),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Attempt open solar-data retrieval with synthetic dual-channel fallback."""
    _configure_logging(verbose)
    analysis = _solar_analysis_config()
    settings = PipelineSettings(output_dir=str(output_dir), analysis=analysis)
    result = SolarRemoteLoader(seed=analysis.random_seed, prefer=source).fetch()
    if result.used_fallback and result.warning:
        console.print(f"[yellow]{result.warning}[/yellow]")
    else:
        console.print(f"[green]Fetched from {result.source} ({target})[/green]")

    import pandas as pd

    cache_dir = output_dir / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_path = cache_dir / "solar_channel_a.csv"
    pd.DataFrame(
        {
            "mjd": result.primary.time_mjd,
            "intensity": result.primary.values,
            "uncertainty": result.primary.uncertainties,
        }
    ).to_csv(cache_path, index=False)
    console.print(f"[green]Cached series:[/green] {cache_path}")
    _run_and_persist(
        settings=settings,
        primary=result.primary,
        secondary=result.secondary,
        output_dir=output_dir,
        figure_name="fetch_solar.png",
    )


if __name__ == "__main__":
    app()
