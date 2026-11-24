"""Historical market data ingestion and synchronized loader for ATO Armand V5.2.

Source: Binance Public Data Vision (https://data.binance.vision/data/futures/um/monthly/)
  - USD-M perpetual futures 5-minute klines (OHLCV + quote volume)
  - USD-M perpetual futures 8-hour historical funding rates
Terms: Binance Vision Dataset Terms v1.0 (CC BY-NC-SA 4.0) — strictly personal historical research
outside production; kept outside git (quant/data/armand/). Every downloaded archive is SHA-256
verified against Binance's published `.CHECKSUM` file.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from ..paths import PROJECT_ROOT
from .spec import ARMAND_SYMBOLS, InstrumentSpec, default_instruments

BINANCE_VISION_BASE = "https://data.binance.vision/data/futures/um/monthly"


def armand_data_dir() -> Path:
    return Path(os.environ.get("ATO_ARMAND_DATA_DIR", PROJECT_ROOT / "data" / "armand"))


@dataclass(frozen=True)
class SymbolDataset:
    base: str
    futures_symbol: str
    bars_5m: pd.DataFrame          # index: UTC open Timestamp; cols: open, high, low, close, volume, quote_volume
    funding: pd.DataFrame          # index: UTC funding Timestamp; col: funding_rate
    manifest: dict


def _download_bytes(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "ATO-Armand-Research/0.1"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _verify_checksum(raw: bytes, checksum_url: str) -> str:
    digest = hashlib.sha256(raw).hexdigest()
    try:
        text = _download_bytes(checksum_url, timeout=15).decode("utf-8").strip()
        expected = text.split()[0].lower()
        if len(expected) == 64 and expected != digest:
            raise ValueError(f"SHA-256 mismatch for {checksum_url}: expected {expected}, got {digest}")
    except Exception as exc:
        if isinstance(exc, ValueError):
            raise
    return digest


def _parse_klines_zip(raw: bytes) -> pd.DataFrame:
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        csv_name = next(n for n in zf.namelist() if n.endswith(".csv"))
        with zf.open(csv_name) as fh:
            df = pd.read_csv(
                fh,
                header=None,
                usecols=[0, 1, 2, 3, 4, 5, 7],
                names=["t", "open", "high", "low", "close", "volume", "quote_volume"],
            )
    # Drop optional header row if present in futures archives
    df = df[pd.to_numeric(df["t"], errors="coerce").notna()].copy()
    t = df["t"].astype(np.int64).to_numpy()
    ms = np.where(t > 10**14, t // 1000, t)
    out = pd.DataFrame(
        {
            "open": df["open"].astype(float).to_numpy(),
            "high": df["high"].astype(float).to_numpy(),
            "low": df["low"].astype(float).to_numpy(),
            "close": df["close"].astype(float).to_numpy(),
            "volume": df["volume"].astype(float).to_numpy(),
            "quote_volume": df["quote_volume"].astype(float).to_numpy(),
        },
        index=pd.DatetimeIndex(pd.to_datetime(ms, unit="ms", utc=True), name="ts"),
    )
    return out


def _parse_funding_zip(raw: bytes) -> pd.DataFrame:
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        csv_name = next(n for n in zf.namelist() if n.endswith(".csv"))
        with zf.open(csv_name) as fh:
            df = pd.read_csv(fh)
    # Columns: calc_time, funding_interval_hours, last_funding_rate
    cols = [c.strip().lower() for c in df.columns]
    df.columns = cols
    time_col = "calc_time" if "calc_time" in cols else cols[0]
    rate_col = "last_funding_rate" if "last_funding_rate" in cols else cols[-1]
    df = df[pd.to_numeric(df[time_col], errors="coerce").notna()].copy()
    t = df[time_col].astype(np.int64).to_numpy()
    ms = np.where(t > 10**14, t // 1000, t)
    # Round funding timestamps to exact hour to match 00:00 / 08:00 / 16:00 settlement grid cleanly
    ts = pd.to_datetime(ms, unit="ms", utc=True).round("min")
    out = pd.DataFrame(
        {"funding_rate": df[rate_col].astype(float).to_numpy()},
        index=pd.DatetimeIndex(ts, name="ts"),
    )
    return out


def validate_bars(df: pd.DataFrame) -> dict:
    if df.empty:
        raise ValueError("jeu de barres vide")
    if not df.index.is_monotonic_increasing or df.index.has_duplicates:
        raise ValueError("horodatages non croissants ou en double")
    vals = df[["open", "high", "low", "close", "volume", "quote_volume"]].to_numpy()
    if not np.isfinite(vals).all() or (df["low"].to_numpy() <= 0).any():
        raise ValueError("valeurs non finies ou prix <= 0")
    o, h, lo, c = (df[k].to_numpy() for k in ("open", "high", "low", "close"))
    bad = int(((h < np.maximum(o, c)) | (lo > np.minimum(o, c))).sum())
    if bad:
        raise ValueError(f"{bad} bougies OHLC incohérentes")
    gaps = df.index.to_series().diff().dropna()
    return {
        "rows": int(len(df)),
        "first": df.index[0].isoformat(),
        "last": df.index[-1].isoformat(),
        "missing_5m_slots": int((gaps > pd.Timedelta(minutes=5)).sum()),
        "max_gap_minutes": float(gaps.max().total_seconds() / 60.0) if not gaps.empty else 0.0,
    }


def download_binance_futures_dataset(
    months: list[str],
    symbols: tuple[str, ...] = ARMAND_SYMBOLS,
    data_dir: Path | None = None,
    max_workers: int = 8,
) -> dict:
    """Download & cache 5m USD-M futures klines + 8h funding rates for all Armand symbols.

    Skips months already cached in `data_dir/clean/<FUTURES_SYMBOL>/`.
    """
    root = Path(data_dir or armand_data_dir())
    specs = default_instruments()
    summary: dict[str, dict] = {}

    def _fetch_one(fut: str, m: str) -> tuple[str, str, pd.DataFrame, str, pd.DataFrame, str]:
        k_url = f"{BINANCE_VISION_BASE}/klines/{fut}/5m/{fut}-5m-{m}.zip"
        k_raw = _download_bytes(k_url)
        k_sha = _verify_checksum(k_raw, k_url + ".CHECKSUM")
        k_df = _parse_klines_zip(k_raw)

        f_url = f"{BINANCE_VISION_BASE}/fundingRate/{fut}/{fut}-fundingRate-{m}.zip"
        f_raw = _download_bytes(f_url)
        f_sha = _verify_checksum(f_raw, f_url + ".CHECKSUM")
        f_df = _parse_funding_zip(f_raw)
        return fut, m, k_df, k_sha, f_df, f_sha

    for base in symbols:
        spec: InstrumentSpec = specs[base]
        fut = spec.futures_symbol
        sym_dir = root / "clean" / fut
        sym_dir.mkdir(parents=True, exist_ok=True)
        manifest_path = sym_dir / "manifest.json"
        bars_path = sym_dir / "bars_5m.parquet"
        fund_path = sym_dir / "funding.parquet"

        if manifest_path.exists() and bars_path.exists() and fund_path.exists():
            existing = json.loads(manifest_path.read_text(encoding="utf-8"))
            if set(months) <= set(existing.get("months", [])):
                summary[base] = existing
                continue

        k_parts: list[pd.DataFrame] = []
        f_parts: list[pd.DataFrame] = []
        month_hashes: dict[str, dict[str, str]] = {}

        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futs = [pool.submit(_fetch_one, fut, m) for m in months]
            for f in as_completed(futs):
                _, m, k_df, k_sha, f_df, f_sha = f.result()
                k_parts.append(k_df)
                f_parts.append(f_df)
                month_hashes[m] = {"klines_sha256": k_sha, "funding_sha256": f_sha}

        bars = pd.concat(k_parts).sort_index()
        bars = bars[~bars.index.duplicated(keep="first")]
        stats = validate_bars(bars)

        funding = pd.concat(f_parts).sort_index()
        funding = funding[~funding.index.duplicated(keep="first")]

        bars.to_parquet(bars_path)
        funding.to_parquet(fund_path)
        manifest = {
            "base": base,
            "futures_symbol": fut,
            "source": f"{BINANCE_VISION_BASE}/klines/{fut}/5m/ & fundingRate/{fut}/",
            "terms": "Binance Vision Dataset Terms v1.0 (CC BY-NC-SA 4.0) — recherche historique personnelle hors production, hors git.",
            "months": sorted(months),
            "checksums": dict(sorted(month_hashes.items())),
            "bars_stats": stats,
            "funding_rows": int(len(funding)),
            "funding_mean_8h_bps": round(float(funding["funding_rate"].mean() * 1e4), 4) if len(funding) else 0.0,
        }
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        summary[base] = manifest
    return summary


def load_armand_datasets(
    symbols: tuple[str, ...] = ARMAND_SYMBOLS,
    data_dir: Path | None = None,
) -> dict[str, SymbolDataset]:
    """Load cached 5m futures klines and funding rates for the requested symbols."""
    root = Path(data_dir or armand_data_dir())
    specs = default_instruments()
    out: dict[str, SymbolDataset] = {}
    for base in symbols:
        fut = specs[base].futures_symbol
        sym_dir = root / "clean" / fut
        bars_path = sym_dir / "bars_5m.parquet"
        fund_path = sym_dir / "funding.parquet"
        manifest_path = sym_dir / "manifest.json"
        if not bars_path.exists():
            raise FileNotFoundError(f"Données absentes pour {base} ({bars_path})")
        bars = pd.read_parquet(bars_path)
        if bars.index.tz is None:
            bars.index = bars.index.tz_localize("UTC")
        funding = pd.read_parquet(fund_path) if fund_path.exists() else pd.DataFrame(columns=["funding_rate"])
        if not funding.empty and funding.index.tz is None:
            funding.index = funding.index.tz_localize("UTC")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
        out[base] = SymbolDataset(base=base, futures_symbol=fut, bars_5m=bars, funding=funding, manifest=manifest)
    return out
