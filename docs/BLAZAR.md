# Blazar branch guide (`feature/blazar`)

Focused workflow for optical blazar light curves (Mrk 421–like), Abastumani R-table format, flare segmentation, and optional two-band lag search.

## Demo figure

![Blazar demo three-panel figure](assets/blazar_demo/demo_mrk421_three_panel.png)

## What each panel means (plain language)

1. **Top — light curve**  
   Brightness versus time after cleaning bad points. Shaded regions mark elevated activity intervals found automatically.

2. **Middle — Lomb–Scargle periodogram**  
   Searches for repeating rhythms in uneven sampling (nights missing because of weather/moon). The peak is a candidate period; FAP estimates how often such a peak could appear by chance.

3. **Bottom — DCF**  
   Compares two bands/channels and estimates whether one lags the other. Appears only when a second series is provided.

## How the calculation flow works (no formulas)

1. Load a table (`MJD`, magnitude, error).  
2. Reject outliers with a robust scatter estimate (MAD / sigma-clip).  
3. Optionally convert magnitudes to flux (mJy) so brightenings point upward.  
4. Segment activity with Bayesian Blocks.  
5. Search periods with Lomb–Scargle and report FAP.  
6. If a second band exists, compute DCF lags.  
7. Export PNG/PDF + CSV/Parquet catalogs.

## Run locally

```bash
git checkout feature/blazar
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -e ".[dev]"

abastumani-pipeline demo --output-dir outputs/blazar_demo

# Real open ZTF r + g (second band enables DCF)
abastumani-pipeline analyze data/mrk421_ztf_r_2020_2022.csv ^
  --secondary data/mrk421_ztf_g_2020_2022.csv ^
  --output-dir outputs/blazar_rg_dcf
```

## Example numbers from the offline demo

- Injected QPO-like timescale around ~21 days recovered in the periodogram.  
- Activity blocks marked on the light curve.  
- Dual-band synthetic secondary enables a DCF panel for presentation.

## Suggested input from Abastumani

A photometric CSV/TXT with columns equivalent to:

`MJD, Magnitude_R, Mag_Err[, Seeing, Airmass]`

If a second filter exists for the same nights, pass it with `--secondary` to enable DCF.
