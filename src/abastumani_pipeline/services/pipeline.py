"""End-to-end analysis orchestration."""

from __future__ import annotations

from dataclasses import dataclass

from abastumani_pipeline.adapters.config import PipelineSettings
from abastumani_pipeline.analysis.dcf import DiscreteCrossCorrelator
from abastumani_pipeline.analysis.flares import BayesianBlocksSegmenter
from abastumani_pipeline.analysis.lomb_scargle import LombScargleAnalyzer
from abastumani_pipeline.domain.models import PipelineResult, TimeSeries
from abastumani_pipeline.ports.analysis import (
    ActivitySegmenter,
    CrossCorrelator,
    PeriodicityAnalyzer,
)
from abastumani_pipeline.services.preprocessing import PreprocessingService


@dataclass(slots=True)
class AnalysisPipeline:
    """Coordinates cleaning, segmentation, periodogram, and optional DCF."""

    settings: PipelineSettings
    preprocessor: PreprocessingService
    segmenter: ActivitySegmenter
    periodicity: PeriodicityAnalyzer
    correlator: CrossCorrelator

    @classmethod
    def create(cls, settings: PipelineSettings | None = None) -> AnalysisPipeline:
        cfg = settings or PipelineSettings()
        return cls(
            settings=cfg,
            preprocessor=PreprocessingService(cfg.analysis, cfg.telescope),
            segmenter=BayesianBlocksSegmenter(cfg.analysis),
            periodicity=LombScargleAnalyzer(cfg.analysis),
            correlator=DiscreteCrossCorrelator(cfg.analysis),
        )

    def run(
        self,
        series: TimeSeries,
        secondary: TimeSeries | None = None,
    ) -> PipelineResult:
        cleaning = self.preprocessor.clean(series)
        events = self.segmenter.detect(cleaning.cleaned)
        periodogram = self.periodicity.analyze(cleaning.cleaned)

        cross = None
        cleaned_secondary = None
        if secondary is not None:
            secondary_cleaning = self.preprocessor.clean(secondary)
            cleaned_secondary = secondary_cleaning.cleaned
            cross = self.correlator.correlate(cleaning.cleaned, cleaned_secondary)

        return PipelineResult(
            series=series,
            cleaned=cleaning.cleaned,
            events=events,
            periodogram=periodogram,
            cross_correlation=cross,
            rejected_points=cleaning.rejected_points,
            secondary=cleaned_secondary,
        )
