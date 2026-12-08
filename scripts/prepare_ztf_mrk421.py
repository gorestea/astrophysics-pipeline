"""Download Mrk 421 ZTF r-band photometry and write Abastumani-format CSV."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import requests


ZTF_URL = (
    "https://irsa.ipac.caltech.edu/cgi-bin/ZTF/nph_light_curves"
    "?POS=CIRCLE%20166.113808%2038.208833%200.0028"
    "&BANDNAME=r&FORMAT=csv"
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("data"))
    parser.add_argument(
        "--verify-ssl",
        action="store_true",
        help="Enable SSL verification (may fail on some Windows Python installs)",
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    response = requests.get(ZTF_URL, timeout=180, verify=args.verify_ssl)
    response.raise_for_status()
    raw_path = args.output_dir / "ztf_mrk421_raw.csv"
    raw_path.write_bytes(response.content)

    frame = pd.read_csv(raw_path)
    frame = frame[frame["filtercode"].astype(str).str.contains("zr", case=False, na=False)]
    frame = frame.sort_values("mjd")
    out = pd.DataFrame(
        {
            "MJD": frame["mjd"].to_numpy(),
            "Magnitude_R": frame["mag"].to_numpy(),
            "Mag_Err": frame["magerr"].to_numpy(),
            "Airmass": frame["airmass"].to_numpy() if "airmass" in frame.columns else None,
        }
    ).dropna(subset=["MJD", "Magnitude_R"])

    full_path = args.output_dir / "mrk421_ztf_r_abastumani_format.csv"
    out.to_csv(full_path, index=False)
    print(f"Wrote {full_path} ({len(out)} rows)")
    print(f"MJD range: {out['MJD'].min():.5f} .. {out['MJD'].max():.5f}")


if __name__ == "__main__":
    main()
