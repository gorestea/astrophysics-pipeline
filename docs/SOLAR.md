# Solar branch guide (`feature/solar`)

Focused workflow for uneven solar / coronal time series: activity segmentation, QPO search, and lag estimation between channels.

## Demo figure

![Solar demo three-panel figure](assets/solar_demo/demo_solar_three_panel.png)

## What each panel means (plain language)

1. **Top — intensity series**  
   Detector intensity versus time, including realistic gaps. Shaded/marked intervals highlight elevated activity blocks.

2. **Middle — Lomb–Scargle periodogram**  
   Looks for oscillatory signals (QPO candidates) even when sampling is uneven. Peak period is reported in minutes for solar demos; FAP indicates chance probability.

3. **Bottom — DCF**  
   Compares two channels (for example AIA 171 vs 193) and estimates propagation lag.

## How the calculation flow works (no formulas)

1. Load one or two intensity/velocity tables (`mjd`, `intensity`, optional uncertainty).  
2. Clean outliers.  
3. Segment active intervals with Bayesian Blocks.  
4. Search QPO-like periods with Lomb–Scargle in a minute-scale window.  
5. If a second channel is provided, estimate DCF lag.  
6. Export figure + catalogs.

## Run locally

```bash
git checkout feature/solar
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -e ".[dev]"

abastumani-pipeline demo --output-dir outputs/solar_demo

# Real SDO/AIA full-disk means (two channels -> DCF)
abastumani-pipeline analyze data/solar/aia171_real_2min.csv ^
  --secondary data/solar/aia193_real_2min.csv ^
  --output-dir outputs/solar_real
```

Refresh AIA samples (requires network):

```bash
python scripts/prepare_aia_jsoc.py
```

## Example numbers from the offline demo

- Recovered QPO-like period ≈ **15 minutes**.  
- DCF lag ≈ **6 minutes** between dual channels.  
- Useful as a talk slide for wave/lag methodology.

## Note on real full-disk AIA

Full-disk mean intensity is excellent for pipeline validation, but localized active-region cutouts usually show clearer wave signatures than whole-Sun averages.
