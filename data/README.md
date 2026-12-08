# Data notes (Kapanadze / Mrk 421)

## Why ZTF (not a live Abastumani dump)

Abastumani Observatory does **not** currently publish a public continuously updated photometric dump for Mrk 421.
Historical Abastumani blazar monitoring often enters the community through **WEBT** campaign archives (request-based), not a public nightly API.

For an open, Abastumani-R–like demonstration we use:

- **Survey:** Zwicky Transient Facility (ZTF)
- **Filter:** `zr` (r-band; close to Johnson-Cousins R used at Abastumani)
- **Target:** Mrk 421 (RA 166.113808°, Dec +38.208833°)
- **Source:** IRSA ZTF light-curve service

## Files

| File | Description |
| --- | --- |
| `ztf_mrk421_raw.csv` | Raw IRSA export |
| `mrk421_ztf_r_abastumani_format.csv` | Columns renamed to Abastumani-like `MJD, Magnitude_R, Mag_Err, Airmass` |
| `mrk421_ztf_r_2020_2022.csv` | Denser subset (2020–2022) for a focused slide |

Refresh:

```bash
python scripts/prepare_ztf_mrk421.py
```

Analyze:

```bash
abastumani-pipeline analyze data/mrk421_ztf_r_abastumani_format.csv --output-dir outputs/kapanadze_real_full
```

## True Abastumani tables

If Prof. Kapanadze provides a local table with `MJD, Magnitude_R, Mag_Err[, Seeing, Airmass]`, run the same `analyze` command on that file. No code change is required.
