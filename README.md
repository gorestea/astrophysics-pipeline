# Abastumani Time-Series Pipeline

Production-oriented Python pipeline for **uneven astrophysical time series**, designed around the shared analytical practice of researchers at the **Abastumani Astrophysical Observatory** (Mount Kanobili, 70-cm meniscus telescope, Johnson–Cousins R).

This repository ships a **clean-architecture shared core** on `main`. Specialist extensions live on dedicated branches:

| Branch | Focus |
| --- | --- |
| `main` | Shared principles, domain model, preprocessing, Bayesian Blocks, Lomb–Scargle + FAP, DCF, offline demo |
| `feature/kapanadze-blazars` | Blazar photometry (Mrk 421, Abastumani R tables, flare catalogs) |
| `feature/zaqarashvili-solar` | Solar / coronal uneven series, QPO search, cross-correlation |

## Scientific context

Both blazar optical monitoring and solar plasma wave studies rely on:

1. Robust cleaning of unevenly sampled measurements
2. Segmentation of elevated activity intervals
3. Periodicity search with **Lomb–Scargle** periodograms (False Alarm Probability)
4. Lag estimation via a **Discrete Cross-Correlation Function (DCF)**

The shared core implements these steps behind stable ports so domain-specific loaders can be swapped without rewriting mathematics.

## Architecture

```
CLI (Typer)
  → Application services (pipeline / preprocessing)
    → Domain models (TimeSeries, ActivityEvent, PeriodogramResult, …)
    ← Adapters (synthetic / local tables / matplotlib / exporters)
    ← Analysis engines (Bayesian Blocks, Lomb–Scargle, DCF)
```

Design goals:

- Strict typing and immutable value objects
- SOLID boundaries via protocols (ports)
- Offline-first demos with deterministic seeds
- English-only repository documentation

## Install

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
pip install -e ".[dev]"
# Optional remote astronomy clients (specialist branches)
pip install -e ".[remote,dev]"
```

Requires **Python 3.11+** (3.12 recommended if your environment is newer than supported scientific wheels).

## Branch: `feature/zaqarashvili-solar`

This checkout specializes the shared core for **Teimuraz Zaqarashvili**:

- Dual-channel synthetic corona-like series with gaps and minute-scale QPOs
- Local solar intensity/velocity table loader (no magnitude→flux assumption)
- Lomb–Scargle + FAP tuned for short periods
- Discrete Cross-Correlation Function (DCF) for propagation lags between channels/heights
- Bayesian Blocks used as activity-interval segmentation
- SDO/AIA fetch hook with automatic synthetic fallback

## Quick start

```bash
abastumani-pipeline demo --output-dir outputs
abastumani-pipeline analyze path/to/solar_channel.csv --secondary path/to/channel_b.csv
abastumani-pipeline fetch --target "SDO/AIA" --output-dir outputs
```

`demo` never requires network access. Periods and DCF lags are reported in minutes for solar presentation convenience.

## Outputs

A successful run writes under `outputs/`:

- `*_three_panel.png` / `.pdf` — light curve + periodogram + DCF
- `cleaned_series.csv` / `.parquet`
- `activity_catalog.csv` / `.parquet`
- `summary.txt`

## Tests

```bash
pytest
```

## Branch workflow for presentations

1. Show `main` — shared principles and math core
2. Check out `feature/kapanadze-blazars` for Bidzina Kapanadze (blazars / flares)
3. Check out `feature/zaqarashvili-solar` for Teimuraz Zaqarashvili (solar QPO / DCF)

## License

MIT
