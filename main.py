"""
Smart Energy Analytics — Pipeline Entry Point.

Orchestrates the Bronze -> Silver data pipeline:
  1. Bronze (optional, when raw external folders are present): ingests
     monthly electrical and environmental CSVs, resamples electrical
     readings to 15-minute intervals, and aligns into data/raw/.
  2. Silver: executes rule-based cleaning, deduplication, physical-range
     filtering, stuck-sensor detection, and time-series imputation into
     data/cleaned/.
"""
import os
from pathlib import Path
import pandas as pd
from src.data_processing import data_ingestion as ingestion, data_transformation as transformation
from src.data_processing import clean_data

root_dir = Path(os.getenv("RAW_SOURCE_DIR", "data/raw_source"))
output_folder = Path("data/raw")
output_folder.mkdir(parents=True, exist_ok=True)


def run_pipeline() -> None:
    """Ingest and time-align raw monthly house CSVs into data/raw/."""
    for house in sorted(root_dir.iterdir()):
        if not house.is_dir():
            continue

        elec_frames = [
            transformation.time_converter(
                df.set_index(pd.to_datetime(df["timestamp"])).drop(columns=["timestamp"]),
                "15min",
                "mean",
            )
            for _, df in ingestion.load_files(house / "Electric_data", "*.csv", "metadata")
        ]
        if not elec_frames:
            continue
        elec_data = pd.concat(elec_frames)

        env_frames = [
            df for _, df in ingestion.load_files(house / "Environmental_data", "*.csv", "metadata")
        ]
        if not env_frames:
            continue
        env_data = pd.concat(env_frames, ignore_index=True)
        env_data = env_data.set_index(pd.to_datetime(env_data["timestamp"])).drop(columns=["timestamp"])

        house_df = elec_data.join(env_data, how="inner")

        out_path = output_folder / f"{house.name}.csv"
        house_df.to_csv(out_path, index=True)
        print(f"Ingestion for {house.name} completed -> {out_path}")


def main() -> None:
    """Run the full Smart Energy Analytics pipeline end to end."""
    raw_ready = all((output_folder / f"{h}.csv").exists() for h in clean_data.HOUSES)
    if not raw_ready and root_dir.exists():
        run_pipeline()
    clean_data.main()


if __name__ == "__main__":
    main()
