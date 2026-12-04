"""
Data Cleaning Module for Smart Energy Analytics.

Performs automated, rule-based data quality cleaning on raw 15-minute
smart meter and environmental house datasets:
  1. Enforces timestamp (datetime64[ns]) and numeric (float64) schemas.
  2. Removes exact duplicate records and verifies timestamp uniqueness.
  3. Flags physically impossible sensor readings using domain bounds.
  4. Detects stuck environmental sensors (6+ consecutive identical values).
  5. Imputes missing numeric sensor values via time-based interpolation
     with column-median fallback.
  6. Reloads and validates the saved CSV output before returning.
"""

from pathlib import Path

import numpy as np
import pandas as pd


INPUT_DIR = Path("data/raw")
OUTPUT_DIR = Path("data/cleaned")

HOUSES = ["House_01", "House_03", "House_04"]

# Physical operating bounds (min, max) for residential smart-meter sensors.
PHYSICAL_BOUNDS = {
    "V": (180.0, 260.0),
    "A": (0.0, 63.0),
    "P_agg": (0.0, 10000.0),
    "ac_1": (0.0, 4000.0),
    "ac_2": (0.0, 4000.0),
    "boiler": (0.0, 5000.0),
    "fridge": (0.0, 1500.0),
    "washing_machine": (0.0, 4000.0),
    "internal_temperature": (-10.0, 60.0),
    "external_temperature": (-20.0, 60.0),
    "external_temparature": (-20.0, 60.0),
    "internal_humidity": (0.0, 100.0),
    "external_humidity": (0.0, 100.0),
}

# Environmental sensors monitored for stuck/frozen consecutive streaks.
STUCK_MONITORED_COLUMNS = [
    "internal_temperature",
    "internal_humidity",
    "external_temperature",
    "external_humidity",
]
STUCK_MIN_STREAK = 6


def load_typed_dataset(path: Path) -> pd.DataFrame:
    """Load a CSV and enforce datetime64[ns] and float64 data types."""
    df = pd.read_csv(path)

    if "timestamp" not in df.columns:
        raise ValueError(f"Missing timestamp column in {path}")

    try:
        df["timestamp"] = pd.to_datetime(
            df["timestamp"], errors="raise"
        ).astype("datetime64[ns]")
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f"Invalid timestamp values in {path}: {error}") from error

    if df["timestamp"].isna().any():
        raise ValueError(f"Missing timestamp values found in {path}")

    numeric_columns = [column for column in df.columns if column != "timestamp"]
    for column in numeric_columns:
        try:
            df[column] = pd.to_numeric(
                df[column], errors="raise"
            ).astype("float64")
        except (TypeError, ValueError) as error:
            raise ValueError(
                f"Column '{column}' in {path} contains non-numeric values"
            ) from error

    return df


def flag_stuck_readings(series: pd.Series, min_streak: int = STUCK_MIN_STREAK) -> pd.Series:
    """Return a boolean mask for repeated values in a consecutive streak >= min_streak."""
    run_ids = (series != series.shift()).cumsum()
    run_lengths = series.groupby(run_ids).transform("count")
    return series.notna() & (run_lengths >= min_streak) & (series == series.shift(1))


def clean_house(house: str) -> dict:
    """Clean one house dataset using rule-based checks and validate the saved output."""
    if house not in HOUSES:
        raise ValueError(f"Unsupported house: {house}")

    input_path = INPUT_DIR / f"{house}.csv"
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    df = load_typed_dataset(input_path)

    required_columns = {"timestamp", "issues"}
    if not required_columns.issubset(df.columns):
        raise ValueError(f"{input_path} must contain timestamp and issues columns")

    original_columns = list(df.columns)

    # 1. Remove exact duplicate rows and sort chronologically.
    input_rows = len(df)
    duplicate_count = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()

    if df["timestamp"].duplicated().any():
        raise ValueError(f"Repeated timestamps remain in {house} after duplicate removal")

    df = df.sort_values("timestamp").reset_index(drop=True)

    # 2. Flag physically impossible readings using domain bounds.
    outlier_count = 0
    for column, (low, high) in PHYSICAL_BOUNDS.items():
        if column not in df.columns:
            continue
        outlier_mask = df[column].notna() & ((df[column] < low) | (df[column] > high))
        count = int(outlier_mask.sum())
        if count:
            outlier_count += count
            df.loc[outlier_mask, column] = np.nan

    # 3. Flag stuck environmental sensor streaks (6+ consecutive identical values).
    stuck_count = 0
    for column in STUCK_MONITORED_COLUMNS:
        if column not in df.columns:
            continue
        stuck_mask = flag_stuck_readings(df[column], STUCK_MIN_STREAK)
        count = int(stuck_mask.sum())
        if count:
            stuck_count += count
            df.loc[stuck_mask, column] = np.nan

    # 4. Impute missing numeric sensor values via time interpolation + median fallback.
    numeric_columns = df.select_dtypes(include="number").columns.tolist()
    sensor_columns = [column for column in numeric_columns if column != "issues"]

    time_indexed = df.set_index("timestamp")
    for column in sensor_columns:
        if time_indexed[column].isna().any():
            interpolated = time_indexed[column].interpolate(method="time")
            median_value = interpolated.median()
            if pd.notna(median_value):
                interpolated = interpolated.fillna(median_value)
            df[column] = interpolated.to_numpy()

    remaining_missing = (
        int(df[sensor_columns].isna().sum().sum()) if sensor_columns else 0
    )
    if remaining_missing != 0:
        raise AssertionError(
            f"Missing numeric sensor values remain in {house}: {remaining_missing}"
        )

    # 5. Save and re-validate the output CSV.
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / f"{house}_cleaned.csv"
    df.to_csv(output_path, index=False, date_format="%Y-%m-%d %H:%M:%S")

    cleaned = load_typed_dataset(output_path)

    if list(cleaned.columns) != original_columns:
        raise AssertionError(f"Cleaned columns do not match input schema for {house}")
    if not cleaned["timestamp"].is_monotonic_increasing:
        raise AssertionError(f"Timestamps are not sorted in {house}")
    if cleaned["timestamp"].duplicated().any():
        raise AssertionError(f"Duplicate timestamps remain in cleaned data for {house}")
    if str(cleaned["timestamp"].dtype) != "datetime64[ns]":
        raise AssertionError(f"Timestamp dtype must be datetime64[ns] in {house}")

    for column in cleaned.columns:
        if column != "timestamp" and cleaned[column].dtype != "float64":
            raise AssertionError(
                f"Column '{column}' must have float64 dtype in {house}, "
                f"got {cleaned[column].dtype}"
            )

    saved_missing = (
        int(cleaned[sensor_columns].isna().sum().sum()) if sensor_columns else 0
    )
    if saved_missing != 0:
        raise AssertionError(
            f"Missing numeric sensor values remain in saved output for {house}: "
            f"{saved_missing}"
        )

    return {
        "house": house,
        "input_rows": input_rows,
        "cleaned_rows": len(cleaned),
        "duplicates_removed": duplicate_count,
        "stuck_readings_detected": stuck_count,
        "outliers_detected": outlier_count,
        "remaining_numeric_sensor_missing": saved_missing,
        "timestamp_dtype": str(cleaned["timestamp"].dtype),
        "numeric_dtype": "float64",
        "output": str(output_path),
    }


def main() -> None:
    """Clean all configured house datasets and print validation results."""
    for house in HOUSES:
        result = clean_house(house)
        print(f"\n{house}")
        print(f"Rows before cleaning: {result['input_rows']}")
        print(f"Rows after cleaning: {result['cleaned_rows']}")
        print(f"Duplicates removed: {result['duplicates_removed']}")
        print(f"Stuck readings detected: {result['stuck_readings_detected']}")
        print(f"Outliers detected: {result['outliers_detected']}")
        print(
            "Remaining missing numeric sensor values: "
            f"{result['remaining_numeric_sensor_missing']}"
        )
        print(f"Timestamp dtype: {result['timestamp_dtype']}")
        print(f"Numeric dtype: {result['numeric_dtype']}")
        print(f"Saved: {result['output']}")

    print("\nAll houses cleaned and validated successfully.")
