"""Typer CLI entry point for the Abastumani time-series pipeline."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from abastumani_pipeline.adapters.abastumani_table import AbastumaniPhotometryLoader
from abastumani_pipeline.adapters.blazar_synthetic import KanobiliBlazarSyntheticLoader
from abastumani_pipeline.adapters.config import AnalysisConfig, PipelineSettings
from abastumani_pipeline.adapters.export import TabularCatalogExporter
from abastumani_pipeline.adapters.plotting import MatplotlibFigureRenderer
from abastumani_pipeline.adapters.remote_blazar import Mrk421RemoteLoader
from abastumani_pipeline.services.pipeline import AnalysisPipeline

app = typer.Typer(
    name="abastumani-pipeline",
    help=(
        "Abastumani blazar time-series pipeline "
        "(Kapanadze branch: Mrk 421, R-band photometry, flare detection)."
    ),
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
    seed: int = typer.Option(421, help="RNG seed for the Kanobili synthetic generator"),
    convert_mag_to_flux: bool = typer.Option(
        True, help="Convert R magnitudes to mJy using Abastumani zero-point"
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Offline Mrk 421–like demo with Abastumani 70-cm night windows and flares."""
    _configure_logging(verbose)
    analysis = AnalysisConfig(random_seed=seed, convert_mag_to_flux=convert_mag_to_flux)
    settings = PipelineSettings(output_dir=str(output_dir), analysis=analysis)
    primary, secondary = KanobiliBlazarSyntheticLoader(seed=seed).load_pair()
    _run_and_persist(
        settings=settings,
        primary=primary,
        secondary=secondary,
        output_dir=output_dir,
        figure_name="demo_mrk421_three_panel.png",
    )


@app.command()
def analyze(
    path: Path = typer.Argument(
        ..., exists=True, readable=True, help="Abastumani table (MJD, Mag_R, Err, ...)"
    ),
    secondary: Optional[Path] = typer.Option(
        None, "--secondary", "-s", help="Optional second-band table for DCF"
    ),
    output_dir: Path = typer.Option(Path("outputs"), "--output-dir", "-o"),
    convert_mag_to_flux: bool = typer.Option(
        True, help="Convert magnitudes to mJy using Abastumani R zero-point"
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Analyze an Abastumani-format photometric table."""
    _configure_logging(verbose)
    analysis = AnalysisConfig(convert_mag_to_flux=convert_mag_to_flux)
    settings = PipelineSettings(output_dir=str(output_dir), analysis=analysis)

    primary = AbastumaniPhotometryLoader(path=path).load()
    secondary_series = (
        AbastumaniPhotometryLoader(path=secondary).load() if secondary is not None else None
    )
    _run_and_persist(
        settings=settings,
        primary=primary,
        secondary=secondary_series,
        output_dir=output_dir,
        figure_name=f"analyze_{path.stem}.png",
    )


@app.command()
def fetch(
    target: str = typer.Option("Mrk 421", help="Blazar target name"),
    source: str = typer.Option(
        "auto", help="Remote backend: auto | ztf | tess | synthetic"
    ),
    output_dir: Path = typer.Option(Path("outputs"), "--output-dir", "-o"),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Fetch Mrk 421 from ZTF/TESS with Kanobili synthetic fallback."""
    _configure_logging(verbose)
    if target.lower().replace(" ", "") not in {"mrk421", "mkn421"}:
        console.print(
            f"[yellow]Specialized remote adapters currently target Mrk 421; "
            f"requested '{target}' will use the same fallback path.[/yellow]"
        )
    analysis = AnalysisConfig(convert_mag_to_flux=True)
    settings = PipelineSettings(output_dir=str(output_dir), analysis=analysis)
    result = Mrk421RemoteLoader(seed=analysis.random_seed, prefer=source).fetch()
    if result.used_fallback and result.warning:
        console.print(f"[yellow]{result.warning}[/yellow]")
    else:
        console.print(f"[green]Fetched from {result.source}[/green]")

    import pandas as pd

    cache_dir = output_dir / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_path = cache_dir / "Mrk_421_lightcurve.csv"
    pd.DataFrame(
        {
            "mjd": result.series.time_mjd,
            "mag_r": result.series.values,
            "err_r": result.series.uncertainties,
        }
    ).to_csv(cache_path, index=False)
    console.print(f"[green]Cached series:[/green] {cache_path}")
    _run_and_persist(
        settings=settings,
        primary=result.series,
        secondary=result.secondary,
        output_dir=output_dir,
        figure_name="fetch_mrk421.png",
    )


if __name__ == "__main__":
    app()
