"""Download real SDO/AIA full-disk mean light curves from JSOC via drms."""

from __future__ import annotations

import argparse
from pathlib import Path

import drms
import numpy as np
import pandas as pd
from astropy.time import Time


def fetch_channel(client: drms.Client, window: str, wave: int) -> pd.DataFrame:
    keys = ["T_REC", "DATAMEAN", "DATARMS", "QUALITY"]
    qstr = f"aia.lev1_euv_12s[{window}][{wave}]"
    frame = client.query(qstr, key=keys)
    if frame.empty:
        raise RuntimeError(f"empty JSOC result for {qstr}")
    frame = frame[frame.QUALITY == 0].copy()
    if frame.empty:
        raise RuntimeError(f"no QUALITY==0 rows for {qstr}")
    return frame


def to_csv(frame: pd.DataFrame, path: Path) -> Path:
    times = drms.to_datetime(frame["T_REC"])
    mjd = Time(times.to_numpy()).mjd
    mean = pd.to_numeric(frame["DATAMEAN"], errors="coerce").to_numpy(dtype=float)
    rms = pd.to_numeric(frame["DATARMS"], errors="coerce").to_numpy(dtype=float)
    fallback = float(np.nanmedian(np.abs(mean - np.nanmedian(mean))))
    unc = np.where(np.isfinite(rms) & (rms > 0), rms, fallback)
    out = pd.DataFrame({"mjd": mjd, "intensity": mean, "uncertainty": unc})
    out = out.replace([np.inf, -np.inf], np.nan).dropna()
    out = out.groupby("mjd", as_index=False).mean()
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False)
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--window",
        default="2025-11-01T00:00:00Z/2d@1m",
        help="JSOC time window, e.g. 2025-11-01T00:00:00Z/2d@1m",
    )
    parser.add_argument("--output-dir", type=Path, default=Path("data/solar"))
    parser.add_argument("--stride", type=int, default=2, help="Keep every Nth point")
    args = parser.parse_args()

    client = drms.Client()
    a = fetch_channel(client, args.window, 171)
    b = fetch_channel(client, args.window, 193)
    a_path = to_csv(a, args.output_dir / "aia171_real.csv")
    b_path = to_csv(b, args.output_dir / "aia193_real.csv")

    if args.stride > 1:
        for path in (a_path, b_path):
            df = pd.read_csv(path).sort_values("mjd").iloc[:: args.stride]
            out = path.with_name(path.stem + f"_{args.stride}minish.csv")
            # Keep explicit 2min naming when stride=2
            if args.stride == 2:
                out = path.with_name(path.stem + "_2min.csv")
            df.to_csv(out, index=False)
            print(f"Wrote {out} ({len(df)} rows)")

    (args.output_dir / "SOURCE.txt").write_text(
        "Source: NASA SDO/AIA via JSOC (drms)\n"
        f"Window: {args.window}\n"
        "Channels: 171 and 193 Angstrom\n"
        "Quantity: DATAMEAN full-disk mean intensity\n",
        encoding="utf-8",
    )
    print(f"Wrote {a_path} and {b_path}")


if __name__ == "__main__":
    main()
