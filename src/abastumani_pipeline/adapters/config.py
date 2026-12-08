"""Runtime configuration for telescope parameters and analysis thresholds."""

from __future__ import annotations

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class TelescopeConfig(BaseSettings):
    """Abastumani 70-cm meniscus telescope photometric defaults."""

    model_config = SettingsConfigDict(env_prefix="ABAS_TEL_", extra="ignore")

    name: str = "Abastumani 70-cm Meniscus"
    aperture_cm: float = 70.0
    filter_name: str = "Johnson-Cousins R"
    site_name: str = "Mount Kanobili"
    latitude_deg: float = 41.754
    longitude_deg: float = 42.824
    elevation_m: float = 1700.0
    # Approximate AB zero-point flux for R-band (mJy) used for mag→flux demos.
    zero_point_flux_mjy: float = 3631.0


class AnalysisConfig(BaseSettings):
    """Shared mathematical thresholds for cleaning and detection."""

    model_config = SettingsConfigDict(env_prefix="ABAS_AN_", extra="ignore")

    clip_method: str = Field(default="mad", pattern="^(mad|sigma)$")
    clip_threshold: float = Field(default=3.0, gt=0.0)
    convert_mag_to_flux: bool = False
    bayesian_ncp_prior: float = Field(default=1.0, gt=0.0)
    min_block_points: int = Field(default=3, ge=2)
    lomb_fap_level: float = Field(default=0.01, gt=0.0, lt=1.0)
    lomb_samples_per_peak: int = Field(default=10, ge=2)
    # Optional period window in days; None keeps Astropy autopower defaults.
    lomb_min_period_days: float | None = Field(default=None, gt=0.0)
    lomb_max_period_days: float | None = Field(default=None, gt=0.0)
    dcf_min_lag_days: float = -30.0
    dcf_max_lag_days: float = 30.0
    dcf_lag_step_days: float = Field(default=1.0, gt=0.0)
    dcf_bin_width_days: float = Field(default=2.0, gt=0.0)
    random_seed: int = 42

    @field_validator("dcf_max_lag_days")
    @classmethod
    def _validate_lag_window(cls, value: float, info: object) -> float:
        data = getattr(info, "data", {}) or {}
        min_lag = data.get("dcf_min_lag_days", -30.0)
        if value <= min_lag:
            raise ValueError("dcf_max_lag_days must be greater than dcf_min_lag_days")
        return value


class PipelineSettings(BaseSettings):
    """Top-level settings composing telescope and analysis configuration."""

    model_config = SettingsConfigDict(env_prefix="ABAS_", extra="ignore")

    output_dir: str = "outputs"
    telescope: TelescopeConfig = Field(default_factory=TelescopeConfig)
    analysis: AnalysisConfig = Field(default_factory=AnalysisConfig)
