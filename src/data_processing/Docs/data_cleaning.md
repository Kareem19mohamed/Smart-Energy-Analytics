# Data Cleaning

## Overview

This module cleans raw 15-minute smart meter and environmental datasets using automated, rule-based data quality checks before loading into the analytical warehouse.

## Supported Cleaning Operations

1. **Duplicate Records:** Removes exact duplicate rows and verifies timestamp uniqueness.
2. **Physical Range Validation (Outliers):** Flags readings outside physical residential operating bounds (voltage, current, aggregate power, appliance loads, temperature, humidity) and sets them to `NaN`.
3. **Stuck Sensor Detection:** Identifies environmental sensor streaks with 6 or more consecutive identical readings and marks repeated values as `NaN`.
4. **Missing Value Imputation:** Fills missing numeric sensor readings using time-based linear interpolation with column-median fallback, excluding the `issues` flag column.
5. **Schema & Type Validation:** Enforces `datetime64[ns]` timestamps and `float64` numeric columns, then reloads and validates the saved CSV output.

## Input

Raw 15-minute house datasets in `data/raw/`:
- `House_01.csv`
- `House_03.csv`
- `House_04.csv`

## Output

Cleaned datasets are saved in `data/cleaned/`:
- `House_01_cleaned.csv`
- `House_03_cleaned.csv`
- `House_04_cleaned.csv`

## Execution

Run from the project root:

```bash
python main.py
```
