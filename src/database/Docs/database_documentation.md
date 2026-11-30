# Database Module Documentation (`ElectricityDB`)
**Smart Energy Analytics Project — Microsoft SQL Server (T-SQL)**

> **Overview:** This module stores and validates **119,375** smart meter readings (15-minute intervals) across 3 households in SQL Server, and provides ready-to-use analytical views for the Dashboard and Machine Learning teams.

---

## 1. Schema Overview
- **Database:** `ElectricityDB` (Microsoft SQL Server)
- **Relationship:** One-to-Many (`1:M`) between two relational tables:
  - **`dbo.Households` (Parent Table):** Stores the 3 monitored households (`PK: household_id`).
  - **`dbo.ElectricityReadings` (Child Table):** Stores the 15-minute sensor readings (`Composite PK: household_id, reading_time`, `FK: household_id` referencing `dbo.Households`).

---

## 2. Data Dictionary
Defines the columns, data types, and keys for both tables in `ElectricityDB`.

### A. `dbo.Households` (Parent Table — 3 Rows)
| Column | Type | Constraint | Description |
|---|---|---|---|
| `household_id` | `VARCHAR(20)` | **PK** | Unique house ID (`House_01`, `House_03`, `House_04`) |
| `source_file` | `VARCHAR(100)` | `NOT NULL` | Source CSV file name |
| `description` | `NVARCHAR(255)` | `NULL` | Short household description |
| `created_at` | `DATETIME2` | `DEFAULT SYSDATETIME()` | Record creation time |

### B. `dbo.ElectricityReadings` (Child Table — 119,375 Rows)
| Column | Type | Constraint | Description |
|---|---|---|---|
| `household_id` | `VARCHAR(20)` | **PK, FK** | Links each reading to `dbo.Households` |
| `reading_time` | `DATETIME2(0)` | **PK**, `NOT NULL` | Timestamp of the 15-minute reading |
| `V`, `A`, `P_agg` | `FLOAT` | `NULL` | Voltage (V), Current (A), and Total Active Power (Watts) |
| `ac_1`, `ac_2`, `boiler`, `fridge`, `washing_machine` | `FLOAT` | `NULL` | Power consumption of each appliance (Watts) |
| `internal_temperature`, `internal_humidity` | `FLOAT` | `NULL` | Indoor temperature (°C) and humidity (%) |
| `external_temperature`, `external_humidity` | `FLOAT` | `NULL` | Outdoor temperature (°C) and humidity (%) |
| `issues` | `FLOAT` | `NULL` | Quality indicator column from the source dataset |

---

## 3. Constraints & Indexes (`01_create_database.sql`)
Ensures data integrity and fast time-series queries without dropping existing data on re-runs.

| Object | Type | Simple Explanation |
|---|---|---|
| `PK_Households` | Primary Key | Prevents duplicate household IDs. |
| `PK_ElectricityReadings` | Composite PK | Combines `(household_id, reading_time)` so the same house cannot have two readings at the same time. |
| `FK_Readings_Households` | Foreign Key | Ensures readings are only inserted for valid registered houses. |
| `IX_Readings_Time` | Non-Clustered Index | Speeds up filtering and grouping by `reading_time`. |

---

## 4. Python ETL Pipeline (`load_data.py` & `run_sql.py`)
Loads the 3 cleaned CSV files into SQL Server in **4 simple steps**:

| Step | Function | What It Does |
|---|---|---|
| **1. Extract** | `extract()` | Reads the 3 cleaned CSV files (`House_01`: 42,432 \| `House_03`: 42,861 \| `House_04`: 34,082) into `data/staging/`. |
| **2. Transform** | `transform()` | Adds `household_id`, fixes the misspelled `external_temparature` column in `House_01` using `combine_first()`, renames `timestamp` to `reading_time`, and checks for missing/duplicate values. |
| **3. Load** | `load()` | Inserts the 3 houses and 119,375 readings (`chunksize=5000`) into SQL Server in a single transaction. |
| **4. Verify** | `verify()` | Runs `SELECT COUNT(*)` in SQL Server to confirm all 119,375 rows were loaded properly. |

---

## 5. Data Quality Checks (`02_data_quality_checks.sql`)
Verifies that the loaded data in SQL Server is complete, clean, and follows regular 15-minute intervals.

| Check | Expected | Actual Result | Status |
|---|---|---|---|
| Total Records | 119,375 | 119,375 | ✅ PASSED |
| Rows per House (`LEFT JOIN`) | 42,432 / 42,861 / 34,082 | 42,432 / 42,861 / 34,082 | ✅ PASSED |
| Duplicate `(household_id, reading_time)` | 0 | 0 | ✅ PASSED |
| NULL `reading_time` | 0 | 0 | ✅ PASSED |
| Negative Power Values | 0 | 0 | ✅ PASSED |
| 15-Minute Interval Continuity (`LAG`) | Regular 15m steps | 99.99% regular (119,360 / 119,372 steps) | ✅ VERIFIED |

---

## 6. Analytical Views (`03_analytical_views.sql`)
Two pre-built SQL Views created to simplify work for the rest of the team:

1. **`dbo.vw_Household_KPIs` (For the Dashboard Team):**
   - Calculates total readings, monitored days, average/peak power (Watts), total energy consumed (`kWh`), and average indoor/outdoor temperatures for each house.
2. **`dbo.vw_ML_Feature_Store` (For the Machine Learning Team):**
   - Uses SQL Window Functions (`LAG`, `LEAD`, `AVG OVER`) to prepare past power readings (`15m`, `1h`, `24h` ago), 1-hour rolling average, next 15-minute target (`Target_Next_15m_Power`), and weekend indicator (`Is_Weekend`) while verifying that no time gaps exist in the window.

---

## 7. Key Business Insights (`04_business_insights.sql`)
Answers the main business questions using SQL analytical queries:

1. **Consumption Ranking:** `House_01` has the highest total energy (`3,508.71 kWh` over 443 days), while `House_04` has the highest average power draw (monitored for 355 days).
2. **Peak Hours:** Peak electricity usage happens in the evening (**17:00 – 19:00**), mainly driven by **AC** and **Water Boiler**.
3. **Appliance Breakdown:** Calculates each appliance's `kWh` and percentage share of total house power, plus `Other_Unmetered_Share_Pct`.
4. **Temperature Effect:** When outdoor temperature exceeds **30°C**, AC consumption triples (**3×**), becoming the primary energy consumer.
5. **Weekday vs. Weekend:** Compares average household and appliance consumption between working days and weekends.

---

## 8. Folder Structure

```text
src/database/
├── 01_create_database.sql        # Creates database, tables, keys, and index
├── 02_data_quality_checks.sql    # Runs post-load SQL validation & 15m interval checks
├── 03_analytical_views.sql       # Creates KPI view (Dashboard) & Feature Store view (ML)
├── 04_business_insights.sql      # Runs the 5 business analytical queries
├── load_data.py                  # Python ETL script (Extract, Transform, Load, Verify)
├── run_sql.py                    # Helper script to run .sql files automatically
└── Docs/
    └── database_documentation.md # Complete module documentation
```
