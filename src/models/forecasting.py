
"""
Household load forecasting with XGBoost (target: P_agg, 15-minute data).

Reads  : SQL Server - ElectricityDB.dbo.ElectricityReadings
Writes : outputs_h<H>/   models, metrics, predictions, summary.csv
         docs/results/   summary_all.csv + summary.png

Horizon is in 15-minute steps: 1 = 15 min, 4 = 1 hour, 96 = 1 day.

Run from the project root:
    python src/models/forecasting.py
    python src/models/forecasting.py --houses House_04 --horizons 4
    python src/models/forecasting.py --skip-direct
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import text
from xgboost import XGBRegressor



ROOT = Path(__file__).resolve().parents[2]


sys.path.insert(0, str(ROOT))

from src.database.load_data import get_engine


TARGET = "P_agg"
STEP = "15min"
HOUSES = ["House_01", "House_03", "House_04"]
HORIZONS = [1, 4, 96]
APPLIANCES = ["ac_1", "ac_2", "boiler", "fridge", "washing_machine"]


def load_house(engine, house: str) -> pd.DataFrame:
    """Load one household directly from SQL Server."""

    query = text("""
        SELECT
            reading_time,
            V,
            A,
            P_agg,
            ac_1,
            ac_2,
            boiler,
            fridge,
            washing_machine,
            issues,
            internal_temperature,
            internal_humidity,
            external_temperature,
            external_humidity
        FROM dbo.ElectricityReadings
        WHERE household_id = :household_id
        ORDER BY reading_time;
    """)

    df = pd.read_sql_query(
        query,
        engine,
        params={"household_id": house}
    )

    if df.empty:
        raise ValueError(
            f"No records found for {house} in dbo.ElectricityReadings"
        )

    df["reading_time"] = pd.to_datetime(df["reading_time"])

    return (
        df.sort_values("reading_time")
          .drop_duplicates("reading_time")
          .set_index("reading_time")
          .asfreq(STEP)
    )


def build_features(d: pd.DataFrame, H: int) -> pd.DataFrame:
    """Every feature is known BEFORE the step being predicted (lags start at H)."""

    X = pd.DataFrame(index=d.index)

    tod = d.index.hour + d.index.minute / 60

    X["hour"] = d.index.hour
    X["dayofweek"] = d.index.dayofweek
    X["month"] = d.index.month
    X["is_weekend"] = d.index.dayofweek.isin([4, 5]).astype(int)
    X["tod_sin"] = np.sin(2 * np.pi * tod / 24)
    X["tod_cos"] = np.cos(2 * np.pi * tod / 24)

    for k in sorted({
        k for k in [H, H + 1, H + 3, H + 7, 96, 192, 672]
        if k >= H
    }):
        X[f"lag_{k}"] = d[TARGET].shift(k)

    past = d[TARGET].shift(H)

    X["roll_mean_1h"] = past.rolling(4).mean()
    X["roll_mean_3h"] = past.rolling(12).mean()
    X["roll_mean_1d"] = past.rolling(96).mean()
    X["roll_std_1d"] = past.rolling(96).std()
    X["roll_max_1d"] = past.rolling(96).max()

    for c in APPLIANCES:
        X[f"{c}_lag"] = d[c].shift(H)

    X["external_temperature"] = d["external_temperature"]
    X["external_humidity"] = d["external_humidity"]

    X["internal_temperature_lag"] = d["internal_temperature"].shift(H)
    X["internal_humidity_lag"] = d["internal_humidity"].shift(H)

    X["temp_diff"] = (
        d["external_temperature"]
        - d["internal_temperature"].shift(H)
    )

    return X



def metrics(y_true, y_pred) -> dict:
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)

    err = y_true - y_pred

    return {
        "MAE": float(np.abs(err).mean()),
        "RMSE": float(np.sqrt((err ** 2).mean())),
        "WAPE": float(
            np.abs(err).sum() / np.abs(y_true).sum() * 100
        )
    }


def fit(X_tr, y_tr, X_va, y_va, objective: str) -> XGBRegressor:
    m = XGBRegressor(
        objective=objective,
        n_estimators=2000,
        learning_rate=0.03,
        max_depth=6,
        min_child_weight=5,
        subsample=0.8,
        colsample_bytree=0.8,
        early_stopping_rounds=50,
        random_state=42,
        n_jobs=-1
    )

    m.fit(
        X_tr,
        y_tr,
        eval_set=[(X_va, y_va)],
        verbose=False
    )

    return m


def run_house(
    engine,
    house: str,
    H: int,
    out: Path,
    skip_direct: bool = False
) -> dict:

    df = load_house(engine, house)

    X = build_features(df, H)
    y = df[TARGET]

    base_col = f"lag_{H}"

    mask = y.notna() & X.notna().all(axis=1)

    X, y = X[mask], y[mask]

    n = len(X)

    # Chronological split 70/15/15
    i1, i2 = int(n * 0.70), int(n * 0.85)

    Xtr, ytr = X.iloc[:i1], y.iloc[:i1]
    Xva, yva = X.iloc[i1:i2], y.iloc[i1:i2]
    Xte, yte = X.iloc[i2:], y.iloc[i2:]

    b_tr = Xtr[base_col]
    b_va = Xva[base_col]
    b_te = Xte[base_col]

    m_delta = fit(
        Xtr,
        ytr - b_tr,
        Xva,
        yva - b_va,
        "reg:absoluteerror"
    )

    preds = pd.DataFrame({
        "actual": yte,
        "naive_last": b_te,
        "naive_1d": Xte["lag_96"] if "lag_96" in Xte else np.nan,
        "xgb_delta": np.clip(
            b_te + m_delta.predict(Xte),
            0,
            None
        ),
    }, index=yte.index)

    m_direct = None

    if not skip_direct:
        m_direct = fit(
            Xtr,
            ytr,
            Xva,
            yva,
            "reg:squarederror"
        )

        preds["xgb_direct"] = np.clip(
            m_direct.predict(Xte),
            0,
            None
        )

    res = {
        c: metrics(preds["actual"], preds[c])
        for c in preds.columns
        if c != "actual" and preds[c].notna().all()
    }

    out.mkdir(parents=True, exist_ok=True)

    m_delta.save_model(out / f"xgb_delta_{house}.json")

    if m_direct is not None:
        m_direct.save_model(out / f"xgb_direct_{house}.json")

    preds.to_csv(out / f"predictions_{house}.csv")

    info = {
        "house": house,
        "horizon_steps": H,
        "features": list(X.columns),
        "delta_base_column": base_col,
        "test_from": str(yte.index.min()),
        "test_to": str(yte.index.max()),
        "rows": {
            "train": len(Xtr),
            "val": len(Xva),
            "test": len(Xte)
        },
        "best_iteration_delta": int(m_delta.best_iteration),
        "metrics": res,
        "top_features_delta": (
            pd.Series(
                m_delta.feature_importances_,
                index=X.columns
            )
            .sort_values(ascending=False)
            .head(5)
            .round(4)
            .to_dict()
        )
    }

    (out / f"metrics_{house}.json").write_text(
        json.dumps(info, indent=2),
        encoding="utf-8"
    )

    row = {
        "horizon": H,
        "house": house
    }

    for name in [
        "naive_last",
        "naive_1d",
        "xgb_direct",
        "xgb_delta"
    ]:
        row[f"{name}_WAPE"] = (
            round(res[name]["WAPE"], 2)
            if name in res
            else np.nan
        )

    row["xgb_delta_MAE"] = round(
        res["xgb_delta"]["MAE"],
        2
    )

    row["improvement_pct"] = round(
        (
            1
            - row["xgb_delta_WAPE"]
            / row["naive_last_WAPE"]
        ) * 100,
        1
    )

    return row


# ------------------------------------------------------------------ report
def horizon_label(h: int) -> str:
    return {
        1: "15 min ahead",
        4: "1 hour ahead",
        96: "1 day ahead"
    }.get(h, f"{h * 15 / 60:g} h ahead")


def make_summary_figure(rows, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")

    import matplotlib.pyplot as plt

    df = pd.DataFrame(rows)

    horizons = sorted(df["horizon"].unique())

    fig, axes = plt.subplots(
        1,
        len(horizons),
        figsize=(4.8 * len(horizons), 4.2),
        sharey=True
    )

    axes = np.atleast_1d(axes)

    for ax, h in zip(axes, horizons):
        d = df[df["horizon"] == h].reset_index(drop=True)

        x, w = np.arange(len(d)), 0.38

        b1 = ax.bar(
            x - w / 2,
            d["naive_last_WAPE"],
            w,
            label="Naive (last value)",
            color="#9aa5b1"
        )

        b2 = ax.bar(
            x + w / 2,
            d["xgb_delta_WAPE"],
            w,
            label="XGBoost (delta)",
            color="#1f77b4"
        )

        for bars in (b1, b2):
            ax.bar_label(
                bars,
                fmt="%.1f",
                fontsize=8,
                padding=2
            )

        ax.set_xticks(x)
        ax.set_xticklabels(
            d["house"].str.replace("_", " ")
        )

        ax.set_title(horizon_label(int(h)))
        ax.grid(axis="y", alpha=0.3)
        ax.set_axisbelow(True)

    axes[0].set_ylabel("WAPE % (lower is better)")
    axes[0].legend(loc="upper left", fontsize=8)

    fig.suptitle(
        "Forecast error: XGBoost vs naive baseline "
        "(chronological hold-out)",
        y=1.02
    )

    fig.tight_layout()

    path.parent.mkdir(parents=True, exist_ok=True)

    fig.savefig(
        path,
        dpi=150,
        bbox_inches="tight"
    )

    plt.close(fig)


# ------------------------------------------------------------------ main
def main() -> None:
    p = argparse.ArgumentParser()

    p.add_argument(
        "--houses",
        nargs="+",
        default=HOUSES
    )

    p.add_argument(
        "--horizons",
        nargs="+",
        type=int,
        default=HORIZONS
    )

    p.add_argument(
        "--skip-direct",
        action="store_true",
        help="train only the delta model (faster)"
    )

    a = p.parse_args()

    root = ROOT

    print("Project root:", root)
    print("Data source: SQL Server - ElectricityDB.dbo.ElectricityReadings")

    engine = get_engine()

    try:
        all_rows = []

        for H in a.horizons:
            out = root / f"outputs_h{H}"

            rows = []

            for house in a.houses:
                row = run_house(
                    engine,
                    house,
                    H,
                    out,
                    a.skip_direct
                )

                rows.append(row)

                print(
                    f"h={H:<3} {house}: "
                    f"naive WAPE={row['naive_last_WAPE']:.1f}%  "
                    f"xgb_delta WAPE={row['xgb_delta_WAPE']:.1f}%  "
                    f"(better by {row['improvement_pct']}%)"
                )

            pd.DataFrame(rows).to_csv(
                out / "summary.csv",
                index=False
            )

            all_rows += rows

        docs = root / "docs" / "results"

        docs.mkdir(
            parents=True,
            exist_ok=True
        )

        summary = pd.DataFrame(all_rows)

        summary.to_csv(
            docs / "summary_all.csv",
            index=False
        )

        make_summary_figure(
            all_rows,
            docs / "summary.png"
        )

        print("\n", summary.to_string(index=False))
        print("\nSaved summary table + figure to", docs)

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
