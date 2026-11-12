"""Frontier lab — market data: raw files are hashed and never modified, cleaned bars are stored apart, and a
period can only be loaded in the role the protocol gives it (a sealed period needs an 'unseal' entry in the registry).
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from ..paths import PROJECT_ROOT
from .registry import Registry

SPEC_PATH = PROJECT_ROOT / "frontier" / "datasets.json"
REGISTRY_PATH = PROJECT_ROOT / "frontier" / "registry" / "trials.jsonl"
COLUMNS = ["open", "high", "low", "close", "spread", "tickvol"]


class DataError(RuntimeError):
    pass


def lab_dir() -> Path:
    return Path(os.environ.get("ATO_FRONTIER_DIR", PROJECT_ROOT / "data" / "frontier"))


def specs(path: Path | None = None) -> dict:
    return json.loads(Path(path or SPEC_PATH).read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_mt5_export(path: Path, point: float) -> pd.DataFrame:
    """Bars of an `ATO_ExportBars` file: index = bar open time (server clock), prices are bid, spread in price units."""
    df = pd.read_csv(path, sep="\t")
    df.columns = [c.strip("<>").lower() for c in df.columns]
    ts = pd.to_datetime(df["date"] + " " + df["time"], format="%Y.%m.%d %H:%M:%S")
    out = pd.DataFrame({"open": df["open"].to_numpy(float), "high": df["high"].to_numpy(float), "low": df["low"].to_numpy(float),
                        "close": df["close"].to_numpy(float), "spread": df["spread"].to_numpy(float) * point,
                        "tickvol": df["tickvol"].to_numpy(float)}, index=pd.DatetimeIndex(ts, name="ts"))
    return out


def read_binance_klines(path: Path, spread_bps: float) -> pd.DataFrame:
    """Bars of a Binance public-archive kline file (zip or csv, no header): index = bar open time in UTC.

    The archive has no quotes: the spread is MODELLED as `spread_bps` basis points of the close (the dataset spec
    says where the figure comes from). Open times are in milliseconds, and in microseconds from 2025 on.
    """
    df = pd.read_csv(path, header=None, usecols=[0, 1, 2, 3, 4, 8], names=["t", "open", "high", "low", "close", "trades"])
    df = df[pd.to_numeric(df["t"], errors="coerce").notna()].astype(float)
    t = df["t"].to_numpy(np.int64)
    ms = np.where(t > 10 ** 14, t // 1000, t)
    out = pd.DataFrame({"open": df["open"].to_numpy(), "high": df["high"].to_numpy(), "low": df["low"].to_numpy(), "close": df["close"].to_numpy(),
                        "spread": df["close"].to_numpy() * spread_bps / 1e4, "tickvol": df["trades"].to_numpy()},
                       index=pd.DatetimeIndex(pd.to_datetime(ms, unit="ms"), name="ts"))
    return out


def validate(bars: pd.DataFrame) -> dict:
    """Integrity counters. A hard defect raises; soft ones are counted and written to the manifest."""
    idx = bars.index
    if not idx.is_monotonic_increasing or idx.has_duplicates:
        raise DataError("horodatages non croissants ou en double")
    o, h, lo, c = (bars[k].to_numpy() for k in ("open", "high", "low", "close"))
    if not np.isfinite(bars[COLUMNS].to_numpy()).all() or (lo <= 0).any() or (bars["spread"] < 0).any():
        raise DataError("valeurs non finies, prix non positifs ou spread négatif")
    bad_ohlc = int(((h < np.maximum(o, c)) | (lo > np.minimum(o, c))).sum())
    if bad_ohlc:
        raise DataError(f"{bad_ohlc} barres incohérentes (haut ou bas contredit par l'ouverture ou la clôture)")
    gaps = idx.to_series().diff().dropna()
    jump = np.abs(np.diff(np.log(c)))
    return {"rows": int(len(bars)), "first": str(idx[0]), "last": str(idx[-1]), "days": int(idx.normalize().nunique()),
            "gaps_over_3_days": int((gaps > pd.Timedelta(days=3)).sum()), "jumps_over_2pct": int((jump > 0.02).sum()),
            "zero_spread_bars": int((bars["spread"] == 0).sum())}


def ingest(dataset: str, files: list[Path], spec_path: Path | None = None) -> dict:
    """Raw → clean, one parquet per calendar year, with a manifest (source hashes, integrity counters).

    A year is built from every file that brings it at least 1,000 bars; once written from given sources it is
    never replaced by others.
    """
    spec = specs(spec_path)[dataset]
    readers = {"mt5_export": lambda f: read_mt5_export(f, spec["point"]), "binance_klines": lambda f: read_binance_klines(f, spec["spread_bps"])}
    if spec["format"] not in readers:
        raise DataError(f"format inconnu : {spec['format']}")
    target = lab_dir() / "clean" / dataset
    target.mkdir(parents=True, exist_ok=True)
    manifest_path = target / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"dataset": dataset, "years": {}}
    frames, sources = [], {}
    for path in sorted(Path(f) for f in files):
        bars = readers[spec["format"]](path)
        counts = bars.groupby(bars.index.year).size()
        kept = counts[counts >= 1000].index
        # A stray bar of a neighbouring year at the edge of a file is dropped: alone, it would make a one-bar "day"
        # and distort every daily quantity (range, ATR) around it.
        frames.append(bars[bars.index.year.isin(kept)])
        for year in kept:
            sources.setdefault(int(year), []).append((path.name, sha256_file(path)))
    merged = pd.concat(frames).sort_index()
    merged = merged[~merged.index.duplicated(keep="first")]
    for year, part in merged.groupby(merged.index.year):
        src = sources.get(int(year))
        if not src:
            continue
        digest = src[0][1] if len(src) == 1 else hashlib.sha256("".join(d for _, d in src).encode()).hexdigest()
        known = manifest["years"].get(str(year))
        if known and known["source_sha256"] != digest:
            raise DataError(f"{dataset} {year} déjà ingéré depuis une autre source : une année ne se remplace pas")
        part.to_parquet(target / f"{year}.parquet")
        manifest["years"][str(year)] = {"source": src[0][0] if len(src) == 1 else f"{len(src)} fichiers, de {src[0][0]} à {src[-1][0]}",
                                        "source_sha256": digest, **validate(part)}
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return manifest


@dataclass(frozen=True)
class Bars:
    dataset: str
    role: str
    spec: dict
    frame: pd.DataFrame

    @property
    def calendar(self) -> pd.DatetimeIndex:
        return pd.DatetimeIndex(self.frame.index.normalize().unique())


def load(dataset: str, role: str, *, candidate: str | None = None, registry: Registry | None = None,
         spec_path: Path | None = None) -> Bars:
    """Bars of ONE role. A sealed role is refused unless the registry holds its unsealing for this frozen candidate."""
    spec = specs(spec_path)[dataset]
    if role not in spec["splits"]:
        raise DataError(f"rôle inconnu pour {dataset} : {role}")
    if role in spec.get("sealed", []) or role == "stress":
        # Sealed periods AND the stress period: only for a frozen candidate, after its own unsealing (lab.run_candidate).
        reg = registry or Registry(REGISTRY_PATH)
        frozen = reg.frozen(candidate) if candidate else None
        if frozen is None or dataset not in [frozen["dataset"], *frozen.get("datasets", [])] or candidate not in reg.unsealed(dataset, role):
            raise DataError(f"{dataset}/{role} est une période scellée : il faut un candidat gelé et son descellement dans le registre")
    start, end = (pd.Timestamp(x) for x in spec["splits"][role])
    parts = []
    for year in range(start.year, end.year + 1):
        path = lab_dir() / "clean" / dataset / f"{year}.parquet"
        if not path.exists():
            raise DataError(f"année absente : {path}")
        parts.append(pd.read_parquet(path))
    frame = pd.concat(parts)
    frame = frame[(frame.index >= start) & (frame.index < end + pd.Timedelta(days=1))]
    return Bars(dataset, role, spec, frame)
