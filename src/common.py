from pathlib import Path
import re
import zipfile

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
JAKARTA_RAW = RAW / "jakarta_ispu"
WEATHER_RAW = RAW / "open_meteo"
PROCESSED = ROOT / "data" / "processed"
TABLES = ROOT / "reports" / "tables"
FIGURES = ROOT / "reports" / "figures"
MODELS = ROOT / "models"
CONFIGS = ROOT / "configs"
START_DATE = pd.Timestamp("2010-01-01")
END_DATE = pd.Timestamp("2021-12-31")

for directory in (PROCESSED, TABLES, FIGURES, MODELS, CONFIGS, JAKARTA_RAW, WEATHER_RAW):
    directory.mkdir(parents=True, exist_ok=True)

ALIASES = {
    "tanggal": "date", "date": "date", "datetime": "date",
    "stasiun": "station", "station": "station", "lokasi": "station",
    "pm2.5": "pm25", "pm_2_5": "pm25", "pm25": "pm25",
    "pm10": "pm10", "so2": "so2", "co": "co", "o3": "o3", "no2": "no2",
    "max": "max", "critical": "critical", "categori": "category",
    "kategori": "category", "category": "category",
}
POLLUTANTS = ["pm25", "pm10", "so2", "co", "o3", "no2"]


def normalize_columns(frame):
    out = frame.copy()
    out.columns = [
        ALIASES.get(re.sub(r"\s+", "", str(column).strip().lower()),
                    re.sub(r"\s+", "", str(column).strip().lower()))
        for column in out.columns
    ]
    return out


def _read_csv_bytes(name, source):
    frame = pd.read_csv(source, low_memory=False)
    frame = normalize_columns(frame)
    frame["source_file"] = name
    return frame


def _select_csv_member(names, source_label):
    csvs = [name for name in names if name.lower().endswith(".csv")]
    consolidated = [name for name in csvs if "_all" in Path(name).stem.lower() or "all_station" in Path(name).stem.lower()]
    if len(consolidated) == 1:
        return consolidated[0]
    if len(csvs) == 1:
        return csvs[0]
    raise ValueError(
        f"{source_label} berisi beberapa CSV tanpa file gabungan yang jelas. "
        f"Pilih satu file gabungan secara eksplisit; ditemukan: {csvs}"
    )


def read_jakarta_files():
    sources = sorted(
        path for path in RAW.rglob("*")
        if path.is_file() and path.suffix.lower() in {".csv", ".xlsx", ".xls", ".zip"}
    )
    if not sources:
        raise FileNotFoundError(
            f"Simpan arsip Kaggle atau CSV gabungan di {JAKARTA_RAW} atau {RAW}"
        )

    consolidated = [path for path in sources if "_all" in path.stem.lower()]
    if consolidated:
        sources = consolidated
    elif len(sources) > 1:
        archives = [path for path in sources if path.suffix.lower() == ".zip"]
        if len(archives) == 1:
            sources = archives
        else:
            raise ValueError(
                "Ditemukan beberapa sumber data. Simpan satu arsip gabungan atau "
                "sisakan satu CSV gabungan agar file per stasiun tidak tergabung ganda: "
                + ", ".join(str(path) for path in sources)
            )

    source = sources[0]
    if source.suffix.lower() == ".zip":
        with zipfile.ZipFile(source) as archive:
            member = _select_csv_member(archive.namelist(), str(source))
            with archive.open(member) as stream:
                data = _read_csv_bytes(f"{source.relative_to(ROOT)}::{member}", stream)
    elif source.suffix.lower() == ".csv":
        data = _read_csv_bytes(str(source.relative_to(ROOT)), source)
    else:
        data = normalize_columns(pd.read_excel(source))
        data["source_file"] = str(source.relative_to(ROOT))

    required = {"date", "station", "max", "category"}
    missing = required - set(data.columns)
    if missing:
        raise ValueError(f"Kolom wajib tidak ditemukan: {sorted(missing)}; tersedia: {list(data.columns)}")

    data["date"] = pd.to_datetime(data["date"], errors="coerce", dayfirst=True).dt.normalize()
    data["station"] = data["station"].astype("string").str.strip()
    data["category"] = data["category"].astype("string").str.strip().str.upper()
    data["category"] = data["category"].replace({"TIDAK ADA DATA": pd.NA, "": pd.NA, "NAN": pd.NA})
    for column in POLLUTANTS + ["max"]:
        if column in data:
            data[column] = pd.to_numeric(data[column], errors="coerce")

    data = data.dropna(subset=["date", "station"])
    data = data.loc[data["date"].between(START_DATE, END_DATE)]
    if data.empty:
        raise ValueError(f"Tidak ada observasi dalam periode {START_DATE.date()} sampai {END_DATE.date()}")
    return data.sort_values(["station", "date"]).reset_index(drop=True)
