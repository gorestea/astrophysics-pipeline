"""Reporting ports for figures and catalog export."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable

from abastumani_pipeline.domain.models import PipelineResult


@runtime_checkable
class FigureRenderer(Protocol):
    """Renders a multi-panel scientific figure from pipeline products."""

    def render(self, result: PipelineResult, output_path: Path) -> Path:
        ...


@runtime_checkable
class CatalogExporter(Protocol):
    """Exports cleaned series and event catalogs to disk."""

    def export(self, result: PipelineResult, output_dir: Path) -> dict[str, Path]:
        ...
