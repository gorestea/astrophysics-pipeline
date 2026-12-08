# Abastumani Time-Series Pipeline

Production-oriented Python pipeline for **uneven astrophysical time series**, designed around research practice at the **Abastumani Astrophysical Observatory** (Mount Kanobili, 70-cm meniscus telescope, Johnson-Cousins R).

Public repository: https://github.com/gorestea/abastumani-ts-pipeline

## Branches

| Branch | Focus | Guide |
| --- | --- | --- |
| `main` | Shared principles and math core | this file |
| `feature/blazar` | Blazar photometry, flares, Abastumani R tables | [`docs/BLAZAR.md`](docs/BLAZAR.md) |
| `feature/solar` | Solar/coronal series, QPO, DCF lags | [`docs/SOLAR.md`](docs/SOLAR.md) |

## Demo previews

### Blazar demo (`feature/blazar`)

![Blazar demo](docs/assets/blazar_demo/demo_mrk421_three_panel.png)

### Solar demo (`feature/solar`)

![Solar demo](docs/assets/solar_demo/demo_solar_three_panel.png)

## Scientific context

Both blazar optical monitoring and solar plasma wave studies rely on:

1. Robust cleaning of unevenly sampled measurements
2. Segmentation of elevated activity intervals
3. Periodicity search with **Lomb-Scargle** periodograms (False Alarm Probability)
4. Lag estimation via a **Discrete Cross-Correlation Function (DCF)**

## Architecture

```
CLI (Typer)
  → Application services (pipeline / preprocessing)
    → Domain models (TimeSeries, ActivityEvent, PeriodogramResult, ...)
    ← Adapters (synthetic / local tables / matplotlib / exporters)
    ← Analysis engines (Bayesian Blocks, Lomb-Scargle, DCF)
```

## Install and run (Windows)

```powershell
cd C:\Users\ShumVV\Desktop\abas
python -m venv .venv
.\.venv\Scripts\activate
pip install -e ".[dev]"
```

### Shared core

```powershell
git checkout main
abastumani-pipeline demo --output-dir outputs\demo_main
```

### Blazar workflow

```powershell
git checkout feature/blazar
pip install -e ".[dev]"
abastumani-pipeline demo --output-dir outputs\demo_blazar
abastumani-pipeline analyze data\mrk421_ztf_r_2020_2022.csv --secondary data\mrk421_ztf_g_2020_2022.csv --output-dir outputs\blazar_rg
```

### Solar workflow

```powershell
git checkout feature/solar
pip install -e ".[dev]"
abastumani-pipeline demo --output-dir outputs\demo_solar
abastumani-pipeline analyze data\solar\aia171_real_2min.csv --secondary data\solar\aia193_real_2min.csv --output-dir outputs\solar_real
```

Open the generated `*.png` files under `outputs\...`.

## Outputs

- `*_three_panel.png` / `.pdf` — light curve + periodogram + DCF
- `cleaned_series.csv` / `.parquet`
- `activity_catalog.csv` / `.parquet`
- `summary.txt`

## Tests

```bash
pytest
```

## License

MIT (permissive open-source default so collaborators can use/fork freely; can be changed if the Observatory prefers another license).
