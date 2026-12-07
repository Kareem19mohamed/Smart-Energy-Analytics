# Smart Energy Analytics

A data engineering and machine learning project for analyzing residential electricity consumption and environmental conditions across multiple households. The project combines data ingestion, data cleaning, ETL orchestration, SQL-based analytics, and XGBoost forecasting.

Developed as a graduation capstone project under the **Digital Egypt Pioneers Initiative (DEPI)**.

---

## Table of Contents

1. [Project Overview](#-project-overview)
2. [Project Objectives](#-project-objectives)
3. [System Architecture](#-system-architecture)
4. [Data Sources and Data Flow](#-data-sources-and-data-flow)
5. [ETL Pipeline with Apache Airflow](#-etl-pipeline-with-apache-airflow)
6. [Data Cleaning and Quality](#-data-cleaning-and-quality)
7. [Database Design and SQL Analytics](#-database-design-and-sql-analytics)
8. [Machine Learning: Energy Forecasting](#-machine-learning-energy-forecasting)
9. [Power BI Energy Dashboard](#-power-bi-energy-dashboard)
10. [Repository Structure](#-repository-structure)
11. [Technology Stack](#-technology-stack)
12. [Getting Started](#-getting-started)
13. [Running the Project](#-running-the-project)
14. [Data Validation and Expected Results](#-data-validation-and-expected-results)
15. [Testing](#-testing)
16. [Troubleshooting](#-troubleshooting)
17. [Current Project Scope](#-current-project-scope)
18. [Acknowledgment](#-acknowledgment)

---

## 📌 Project Overview

Smart Energy Analytics is a data analytics and forecasting platform designed to process residential electricity consumption data together with environmental measurements.

The project works with high-frequency smart meter readings and environmental data, prepares and cleans the datasets, stores the resulting records in a SQL Server database, and provides analytical data structures for further analysis and machine learning.

The project is organized into the following main components:

- **Data ingestion:** Reads and combines monthly electrical and environmental source files.
- **Data cleaning:** Handles duplicate records, invalid values, outliers, stuck-sensor readings, and missing values.
- **ETL orchestration:** Uses Apache Airflow running in Docker to coordinate the database-oriented ETL workflow.
- **Data warehouse:** Stores household information and electricity readings in SQL Server.
- **SQL analytics:** Creates analytical views and provides data quality and business-insight queries.
- **Forecasting:** Uses XGBoost to predict future electricity consumption for multiple forecasting horizons.

The Airflow ETL workflow, local ingestion and cleaning scripts, SQL loading process, and forecasting program are separate execution paths in the current implementation. Their roles and execution instructions are described below.

---

## 🎯 Project Objectives

- Build a structured data pipeline for residential energy datasets.
- Combine electrical readings with environmental measurements.
- Standardize and clean time-series data before loading it into the database.
- Orchestrate the database ETL workflow using Apache Airflow.
- Store household and electricity data in a relational SQL Server database.
- Create analytical SQL views for household KPIs and machine learning features.
- Analyze electricity consumption patterns and environmental effects.
- Develop forecasting models using XGBoost.
- Evaluate forecasting performance against a naive baseline.

---

## 🏗️ System Architecture

The project contains four main processing areas:

1. **Source preparation and ingestion:** Processes the original monthly source files and prepares household datasets.
2. **ETL and data warehouse:** Cleans the available raw CSV files, stages and validates the data, and loads it into SQL Server through the Airflow workflow and database scripts.
3. **SQL analytics:** Provides household KPI and machine learning feature views, along with additional SQL analysis scripts.
4. **Machine learning:** Reads household electricity readings directly from SQL Server and trains forecasting models independently of the Airflow workflow.

### High-level architecture

```text
                 Original Monthly Source Data
                  /                       \
         Electrical Data             Environmental Data
                  \                       /
                   \                     /
                    Data Ingestion & Transformation
                              |
                              v
                          data/raw/
                              |
                              v                              
                    Airflow ETL Workflow
                            |
                            v
                    extract_source
                            |
                            v
                    data/cleaned/
                            |
                            v
                Data Cleaning (clean_data.py)
                            |
                            v
                    data/staging/
                            |
                            v
                    Data Transformation
                            |
                            v
                        SQL Server
                        ElectricityDB
                     /         \       |______________
                    |           |                     |
                    |           |                     |
                    |           |                     |
                    |           |                     |
                    |           |                     v 
                    |           |                  Dashboard powerBi             
                    v           v
            Analytical SQL      XGBoost Forecasting
            Views & Queries           |
                                      v
                              Evaluation Results
```

**Important:** The diagram shows the project's processing components and their data relationships. It does not mean that every component is currently executed by one Airflow DAG. The Airflow DAG coordinates the eight database ETL tasks described in the next section. Source ingestion and forecasting are executed separately.

---

## 🔄 Data Sources and Data Flow

### Source datasets

The project uses two types of monthly datasets for each household:

- **Electrical data:** Smart meter readings and electricity consumption measurements.
- **Environmental data:** Environmental and weather-related measurements associated with the household.

The original source data is organized by household and month. Metadata files are excluded during source preparation to avoid mixing household specifications with measurement records.

### Source data preparation

The local ingestion and transformation modules are responsible for preparing the original monthly files:

```text
target_houses/
├── house_1/
│   ├── Electric_data/
│   │   ├── 2023_01.csv
│   │   └── ...
│   └── Environmental_data/
│       ├── 2023_01.csv
│       └── ...
```

The preparation process includes:

1. Discovering monthly files.
2. Excluding metadata files.
3. Reading and converting datetime values.
4. Resampling electrical measurements to a 15-minute frequency.
5. Combining monthly electrical data.
6. Aligning electrical and environmental records using their datetime index.
7. Writing the prepared household datasets.

The source preparation code is available in:

- `src/data_processing/data_ingestion.py`
- `src/data_processing/data_transformation.py`

The local entry point is `main.py`. Its ingestion behavior and configured source paths are controlled by the project code and environment configuration.

### ETL input and output directories

The database-oriented cleaning workflow uses the following directories:

| Directory | Purpose |
|---|---|
| `data/raw/` | CSV input files consumed by the cleaning stage |
| `data/cleaned/` | Cleaned household datasets |
| `data/staging/` | Temporary files used during database preparation and loading |

The current Airflow extraction task reads the following input files:

```text
data/raw/
├── House_01.csv
├── House_03.csv
└── House_04.csv
```

The cleaning stage writes cleaned files to `data/cleaned/`.

### Data flow in the Airflow ETL workflow

```text
data/raw/
    |
    v
Extract Source
    |
    v
Clean Data
    |
    v
data/cleaned/
    |
    v
Stage Cleaned Files
    |
    v
data/staging/
    |
    v
Transform & Validate
    |
    v
SQL Server
    |
    v
Analytical Views
```

The current workflow processes **House_01, House_03, and House_04**.

---

## ⚙️ ETL Pipeline with Apache Airflow

Apache Airflow is used to orchestrate the database ETL workflow. It runs through Docker services and defines a DAG named `energy_etl`.

The DAG contains eight tasks arranged in a sequential workflow.

### DAG workflow

```text
extract_source
      |
      v
  clean_data
      |
      v
 stage_cleaned
      |
      v
   transform
      |
      v
 create_schema
      |
      v
     load
      |
      v
    verify
      |
      v
 create_views
```

### Task descriptions

| # | Task | Description |
|---:|---|---|
| 1 | `extract_source` | Reads the source CSV files for the selected households and checks that the required files are available. |
| 2 | `clean_data` | Runs the data cleaning process and generates cleaned household datasets. |
| 3 | `stage_cleaned` | Copies the cleaned household files into the staging directory. |
| 4 | `transform` | Prepares the staged data, standardizes column names, adds household identifiers, and validates the data before loading. |
| 5 | `create_schema` | Executes the database creation script to prepare the required tables and database objects. |
| 6 | `load` | Loads household and electricity reading records into SQL Server. |
| 7 | `verify` | Checks the loaded record counts against the expected values. |
| 8 | `create_views` | Executes the analytical views SQL script. |

### Orchestration configuration

The DAG is defined in:

```text
dags/energy_etl_dag.py
```

The workflow uses task dependencies to enforce the execution order. Tasks are configured with retries to help recover from temporary failures.

### Local processing versus Airflow

Not every project component is part of the DAG:

| Component | Execution method |
|---|---|
| Original monthly data ingestion | Local Python entry point (`main.py`) |
| Data cleaning | Python cleaning module, also called by the DAG |
| Database ETL workflow | Apache Airflow DAG (`energy_etl`) |
| SQL scripts | Airflow tasks or manual SQL execution, depending on the script |
| XGBoost forecasting | Standalone Python program |
| Forecasting experiments | Jupyter Notebook |

The local ingestion process and the Airflow cleaning input must use compatible data files and schemas. In particular, the current cleaning implementation expects the columns required by `clean_data.py`, including `timestamp` and `issues`. The original ingestion output does not automatically provide the `issues` field. Therefore, the local ingestion output should not be assumed to be directly interchangeable with the current Airflow cleaning input without the required schema preparation.

---

## 🧹 Data Cleaning and Quality

Data cleaning is implemented in:

```text
src/data_processing/clean_data.py
```

The cleaning process prepares the input data for downstream database loading and forecasting.

### Main cleaning operations

- **Data loading and type handling:** Reads household CSV files and prepares the required data types.
- **Duplicate removal:** Detects and removes duplicate records.
- **Physical-bound validation:** Identifies values outside acceptable physical ranges.
- **Stuck-sensor detection:** Detects repeated sensor readings that remain unchanged for suspicious periods.
- **Missing-value handling:** Fills missing values using interpolation and median-based methods, as implemented in the cleaning module.
- **Post-cleaning validation:** Re-reads and validates the generated cleaned datasets.

### Data quality checks

The database loading process also validates the transformed datasets before inserting them into SQL Server. These checks include:

- Required column validation.
- Expected row-count validation.
- NULL timestamp checks.
- Duplicate household/time-key checks.
- Column-name standardization.
- Handling the `external_temparature` / `external_temperature` naming difference in House_01.

The cleaning and loading stages use separate validation responsibilities: the cleaning module prepares the data, while the database transformation and loading code checks the warehouse input contract.

---

## 🗄️ Database Design and SQL Analytics

SQL Server is used as the relational storage layer for the project.

The database is named:

```text
ElectricityDB
```

The SQL scripts are located in:

```text
src/database/
```

### Database tables

| Table | Description |
|---|---|
| `dbo.Households` | Stores household-level information. |
| `dbo.ElectricityReadings` | Stores electricity readings associated with each household. |

### Database relationships

The database uses a one-to-many relationship:

```text
Households
    |
    | 1
    |
    | N
    v
ElectricityReadings
```

The electricity readings table uses a composite key based on:

- `household_id`
- `reading_time`

The database schema also defines the relevant primary key, foreign key, and time-based index.

### SQL scripts

| Script | Purpose | Execution |
|---|---|---|
| `01_create_database.sql` | Creates the database objects, tables, keys, and index. | Airflow `create_schema` task |
| `02_data_quality_checks.sql` | Runs post-load data quality checks and reports their status. | Manual |
| `03_analytical_views.sql` | Creates `vw_Household_KPIs` and `vw_ML_Feature_Store`. | Airflow `create_views` task |
| `04_business_insights.sql` | Contains business analysis queries for consumption patterns and environmental effects. | Manual |

### Analytical views

**`vw_Household_KPIs`**

Provides household-level analytical information for reporting and consumption analysis.

**`vw_ML_Feature_Store`**

Provides machine learning-oriented features, including lag values, rolling averages, and a next-step target.

The current forecasting script reads household readings directly from `dbo.ElectricityReadings` and builds its features in Python. It does not query `vw_ML_Feature_Store`; the SQL feature view remains available as a separate analytical database layer.

### Data loading and verification

The loading implementation is available in:

```text
src/database/load_data.py
```

It prepares and validates the household data before loading it into SQL Server. It also checks the loaded row counts against the expected warehouse counts.

The SQL execution helper is:

```text
src/database/run_sql.py
```

---

## 🤖 Machine Learning: Energy Forecasting

The project includes an electricity consumption forecasting module based on **XGBoost**.

The forecasting implementation is located at:

```text
src/models/forecasting.py
```

An accompanying Jupyter Notebook is available at:

```text
src/models/xgboost_all_houses.ipynb
```

### Forecasting objective

The model predicts future electricity consumption (`P_agg`) using records loaded from `dbo.ElectricityReadings` in the `ElectricityDB` SQL Server database. It supports:

- House_01
- House_03
- House_04

### Forecasting horizons

| Horizon | Steps | Forecast period |
|---|---:|---|
| Short-term | 1 | 15 minutes |
| Hourly | 4 | 1 hour |
| Daily | 96 | 1 day |

### Model approach

The forecasting implementation includes:

- Time-series feature engineering.
- Lag-based features.
- Chronological data splitting.
- XGBoost delta forecasting.
- A naive last-known-value baseline.
- Forecast evaluation using Weighted Absolute Percentage Error (WAPE).

The data is split chronologically into:

- 70% training data.
- 15% validation data.
- 15% testing data.

The delta model predicts the change relative to the last known consumption value. This allows its predictions to be evaluated against a simple naive baseline.

### Forecasting results

The following results are the documented WAPE percentages. Lower values indicate better forecasting performance.

| Forecast Horizon | House_01 | House_03 | House_04 |
|---|---:|---:|---:|
| 15 minutes | 25.7 → 24.1 | 40.4 → 28.4 | 35.5 → 27.7 |
| 1 hour | 49.8 → 40.1 | 74.1 → 51.0 | 59.8 → 50.6 |
| 1 day | 99.9 → 84.2 | 93.1 → 67.8 | 90.1 → 60.8 |

*Values are shown as naive baseline WAPE → XGBoost delta WAPE.*

The documented results show that the XGBoost delta model improves on the naive baseline across the nine household and horizon combinations.

### Forecasting dependencies

The forecasting dependencies are maintained separately in:

```text
requirements-ml.txt
```

The Airflow image uses the core project requirements. XGBoost is not included in the Airflow image in the current setup, because forecasting is executed independently.

### Running forecasting

The forecasting program reads data directly from `ElectricityDB.dbo.ElectricityReadings`. It filters records by `household_id`, orders them by `reading_time`, and builds the forecasting features in Python. It does not read from `data/cleaned/` and does not modify the SQL Server source records.

The script reuses the `get_engine()` connection function from `src/database/load_data.py`. By default, the local connection settings are `SQL_SERVER=localhost`, `SQL_PORT=1433`, `SQL_DATABASE=ElectricityDB`, and `SQL_DRIVER=ODBC Driver 17 for SQL Server`. If `SQL_USER` is not set, the connection helper uses Windows Authentication. For Docker or SQL Authentication, configure the corresponding environment variables as described in the Getting Started section.

Install the machine learning requirements:

```powershell
pip install -r requirements-ml.txt
```

Make sure SQL Server is running and that `dbo.ElectricityReadings` contains records for the selected household.

Run a quick check for one household and one horizon:

```powershell
python src/models/forecasting.py --houses House_04 --horizons 4 --skip-direct
```

Run the full forecasting workflow:

```powershell
python src/models/forecasting.py
```

Use `--skip-direct` to train only the delta model and skip the direct model.

Generated outputs include trained models, predictions, and evaluation metrics. The exact output directories are generated locally and are not committed as model artifacts.

The documented summary files are:

```text
docs/results/
├── summary_all.csv
└── summary.png
```

The forecasting documentation and experiment outputs should be kept consistent with the current implementation.

---


## 📊 Power BI Energy Dashboard

The project includes an interactive Power BI report for analyzing household electricity consumption, environmental conditions, and forecasting performance across the three supported households.

**Report file:** `Dashboard/Energy.pbix`  
**Required application:** Power BI Desktop  
**Data source:** Microsoft SQL Server — `ElectricityDB`

The dashboard documentation in this section describes the SQL Server-based setup. Power BI should retrieve its consumption data from the project database, rather than connecting directly to the intermediate CSV files in `data/cleaned/`.

### Dashboard Pages

The report contains six pages. Each page includes a **House** slicer to filter the visuals by household or compare the available households.

| # | Page | Main visuals | What it shows |
|---|---|---|---|
| 1 | **Voltage and power with temperature** | House slicer, combo chart (Total Power columns and external temperature line), average voltage line chart, KPI cards | Electricity consumption and voltage over time, and the relationship between consumption and outdoor temperature. |
| 2 | **Power through time** | House slicer, line chart with date hierarchy, column chart of Total Power by hour | Long-term consumption trends and the daily load profile. |
| 3 | **Details about consumption** | House slicer, donut chart | Appliance consumption share for `ac_1`, `ac_2`, `boiler`, `fridge`, and `washing_machine`. |
| 4 | **Prediction P1 (15 min)** | House slicer, clustered column chart, ribbon chart | Actual versus predicted consumption 15 minutes ahead. |
| 5 | **Prediction P2 (1 hr)** | House slicer, clustered column chart, ribbon chart | Actual versus predicted consumption one hour ahead. |
| 6 | **Prediction P3 (1 day)** | House slicer, clustered column chart, ribbon chart | Actual versus predicted consumption 24 hours ahead. |

### Forecasting Pages (Pages 4–6)

Each forecasting page compares measured consumption with four prediction approaches:

| Series | Description |
|---|---|
| `actual` | Measured electricity consumption. |
| `naive_last` | Baseline prediction using the last known value. |
| `naive_1d` | Baseline prediction using the value at the same time on the previous day. |
| `xgb_delta` | XGBoost model predicting the change from the last known value. |
| `xgb_direct` | XGBoost model predicting the consumption value directly. |

The clustered column chart displays all five series. The ribbon chart compares `actual` with the two XGBoost models and shows their relative ranking over time.

| Page | Forecast horizon | Steps |
|---|---:|---:|
| Prediction P1 | 15 minutes | 1 |
| Prediction P2 | 1 hour | 4 |
| Prediction P3 | 1 day | 96 |

### SQL Server Data Source and Model

The main source for the dashboard is the `ElectricityDB` database in Microsoft SQL Server.

| SQL Server object | Dashboard purpose |
|---|---|
| `dbo.Households` | Household information and household identifiers. |
| `dbo.ElectricityReadings` | Main electricity-reading data, including household identifiers and timestamps. |
| `dbo.vw_Household_KPIs` | Analytical view for household-level KPI reporting. |
| `dbo.vw_ML_Feature_Store` | Analytical view containing machine-learning-oriented features. |
| `predictions_all_houses_h1` | Prediction data for the 15-minute forecast page. |
| `predictions_all_houses_h4` | Prediction data for the 1-hour forecast page. |
| `predictions_all_houses_h96` | Prediction data for the 1-day forecast page. |

The core database relationship is one-to-many:

```text
dbo.Households
      |
      | 1
      |
      | N
      v
dbo.ElectricityReadings
```

In Power BI Model view, relate the household identifier in `dbo.Households` to the corresponding household identifier in `dbo.ElectricityReadings`. Use the relationship and date fields consistently so the House slicer and time filters affect the relevant visuals.

The report uses the measures `Total Power` and `Avg Voltage`. Appliance, voltage, and external-temperature visuals require the corresponding source columns to be available from the selected SQL tables or views. If a required field is not exposed by the current database objects, add it through an appropriate SQL view or table before using it in the report.

**Forecasting data availability:** The current database schema documented in this project creates `dbo.Households` and `dbo.ElectricityReadings`, while `03_analytical_views.sql` creates `vw_Household_KPIs` and `vw_ML_Feature_Store`. The forecasting script reads source readings from SQL Server but generates prediction outputs separately. The three `predictions_all_houses_*` objects listed above are required by the forecasting pages; they are not listed as objects created by the current `01_create_database.sql` script or by the existing eight-task Airflow DAG. If they are not already present in your database, the prediction outputs must be loaded into SQL Server and exposed with the required columns before those pages can be refreshed from SQL Server.

Each prediction dataset should contain, at minimum, the household identifier, forecast timestamp, actual value, and the prediction fields used by the report: `naive_last`, `naive_1d`, `xgb_delta`, and `xgb_direct`. Keep the column names and data types consistent with the Power BI model.

### Connecting Power BI to SQL Server

1. Make sure SQL Server is running and `ElectricityDB` is available.
2. Open `Dashboard/Energy.pbix` in Power BI Desktop.
3. Select **Home → Get data → SQL Server**.
4. Enter the SQL Server instance name used by your local installation and set the database to `ElectricityDB`.
5. Select **Import** or **DirectQuery**, depending on the report's intended storage mode and performance requirements.
6. Select the required tables and views, including `dbo.Households`, `dbo.ElectricityReadings`, and the analytical views used by the report. Select the prediction tables after they have been created and loaded.
7. Sign in using the authentication method configured for your SQL Server instance.
8. Use **Transform data** if column names or data types need adjustment, then select **Close & Apply**.
9. In **Model view**, verify the household relationship and check that date fields have the correct data types.
10. Refresh the report and confirm that the House slicer filters the visuals correctly.

If Power BI asks for the connection details again after the project is moved to another computer, update them through **File → Options and settings → Data source settings**. The SQL Server name and authentication details are machine-specific; do not store passwords in the repository.

### How to Use

1. Open `Energy.pbix` in Power BI Desktop.
2. Confirm that the data source points to the correct SQL Server instance and `ElectricityDB` database.
3. Refresh the report after the required tables and views are available.
4. Use the **House** slicer on each page to select a household or compare the available households.
5. On charts with a date hierarchy, use the drill-down controls to move between year, quarter, month, and lower time levels where available.
6. Navigate between report pages using the page tabs at the bottom of Power BI Desktop.

### Key Insights

The following values are the documented dashboard results. They should be checked again after connecting or refreshing the report from the current SQL Server database.

**Consumption**

- The boiler is the largest appliance consumer (about 29.6% of appliance consumption), followed by `ac_2` (27.4%) and `ac_1` (22.6%). The two air conditioners together account for roughly half.
- The fridge accounts for 17.1%, while the washing machine is the smallest contributor at 3.3%.
- Daily consumption rises from about 15:00, peaks around 18:00, and falls after 21:00. The lowest hours are reported between 00:00 and 03:00.
- Consumption is higher in both cold and hot months, with reported peaks in February and July 2023.
- House 1 has the highest reported total power (14.03M), followed by House 3 (11.65M) and House 4 (11.27M).
- Average voltage is approximately 231.7 V and is relatively stable, with daily averages varying by less than 0.5 V.

**Forecasting**

Forecasting error is evaluated using Mean Absolute Error (MAE); lower values indicate better performance.

- Forecast error increases with the horizon for every model in the documented results.
- `xgb_delta` has the lowest reported MAE for all three houses across all three horizons.
- `xgb_direct` performs better than the other models on RMSE in most reported cases, indicating better handling of larger errors in those cases.
- `naive_last` can look close to `actual` in a column chart because it is based on a shifted actual value. Visual similarity alone does not mean it has the lowest forecasting error; MAE and RMSE should be used for evaluation.
- At the 1-day horizon (`h96`), `naive_last` and `naive_1d` represent the same baseline series.

| House | Horizon | MAE: naive_last | MAE: xgb_delta | MAE: xgb_direct |
|---|---|---:|---:|---:|
| House 1 | 15 min | 113.5 | **106.2** | 124.2 |
| House 1 | 1 hr | 220.0 | **177.1** | 310.7 |
| House 1 | 1 day | 438.8 | **344.0** | 437.2 |
| House 3 | 15 min | 95.3 | **67.1** | 97.4 |
| House 3 | 1 hr | 174.9 | **120.3** | 197.8 |
| House 3 | 1 day | 214.1 | **160.4** | 226.4 |
| House 4 | 15 min | 93.3 | **72.7** | 96.5 |
| House 4 | 1 hr | 157.1 | **133.0** | 157.6 |
| House 4 | 1 day | 238.0 | **162.3** | 217.9 |

**Note:** Monthly totals are affected by the available date ranges. House 4 starts in October 2022 and House 3 starts in July 2022, so early monthly totals may include fewer households.

### Screenshots

The following screenshots show the six report pages. The image paths are relative to the repository root:

| Voltage and power with temperature | Power through time |
|---|---|
| ![Voltage and power with temperature](Dashboard/preview/page1_voltage_power_temperature.png) | ![Power through time](Dashboard/preview/page2_power_through_time.png) |
| Appliance consumption | Prediction 15 min |
| ![Appliance consumption](Dashboard/preview/page3_appliance_consumption.png) | ![Prediction 15 min](Dashboard/preview/page4_prediction_15min.png) |
| Prediction 1 hr | Prediction 1 day |
| ![Prediction 1 hr](Dashboard/preview/page5_prediction_1hr.png) | ![Prediction 1 day](Dashboard/preview/page6_prediction_1day.png) |

### Dashboard Requirements and Limitations

- Power BI Desktop is required to open and edit the `.pbix` report.
- SQL Server must be running and accessible from the computer running Power BI.
- `ElectricityDB` must contain the household and electricity-reading data.
- The analytical views must be created before they are selected as Power BI sources.
- Forecasting pages require their prediction datasets to be loaded into SQL Server. The current forecasting script's separate output files do not automatically create these SQL Server tables.
- Appliance, voltage, and external-temperature visuals require their corresponding fields to be available from the SQL Server source objects.
- Revalidate the documented insight values after refreshing the report from SQL Server.

---

## 📁 Repository Structure

```text
Smart-Energy-Analytics/
|
|──Dashboard/
|    └──Energy.pbix
├── dags/
│   └── energy_etl_dag.py
│
├── data/
│   ├── raw/
│   ├── cleaned/
│   └── staging/
│
├── docs/
│   └── results/
│       ├── summary_all.csv
│       └── summary.png
│
├── src/
│   ├── data_processing/
│   │   ├── data_ingestion.py
│   │   ├── data_transformation.py
│   │   └── clean_data.py
│   │
│   ├── database/
│   │   ├── load_data.py
│   │   ├── run_sql.py
│   │   ├── 01_create_database.sql
│   │   ├── 02_data_quality_checks.sql
│   │   ├── 03_analytical_views.sql
│   │   └── 04_business_insights.sql
│   │
│   ├── models/
│   │   ├── forecasting.py
│   │   └── xgboost_all_houses.ipynb
│   │
│
├── main.py
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── requirements.txt
├── requirements-ml.txt
├── .gitignore
└── README.md
```

*Some data and output directories are created locally during execution and may not be included in Git.*

---

## 🧰 Technology Stack

| Area | Technologies |
|---|---|
| Programming Language | Python |
| Data Processing | Pandas, NumPy, Pathlib |
| Data Ingestion | Python, Pandas |
| ETL Orchestration | Apache Airflow |
| Containerization | Docker, Docker Compose |
| Relational Database | Microsoft SQL Server |
| Database Connectivity | SQLAlchemy, pyodbc |
| Machine Learning | XGBoost |
| Data Analysis | Pandas, Jupyter Notebook |
| Visualization and Reporting | Matplotlib, SQL analytical views |
| Version Control | Git, GitHub |

---

## 🚀 Getting Started

### Prerequisites

Install or prepare the following tools:

- Python 3.10 or later.
- Git.
- Docker Desktop.
- Microsoft SQL Server.
- Microsoft ODBC Driver for SQL Server.
- SQL Server command-line tools (`sqlcmd`) for the documented database commands.

For the Docker-based workflow, Docker Desktop must be running. SQL Server must accept TCP/IP connections on port `1433`, and the required authentication mode must be configured.

### 1. Clone the repository

```powershell
git clone https://github.com/your-username/Smart-Energy-Analytics.git
cd Smart-Energy-Analytics
```

Replace `your-username` with the repository owner's GitHub username or use the actual repository URL.

### 2. Configure environment variables

Create a local environment file:

```powershell
Copy-Item .env.example .env
```

Update the values in `.env` according to your local SQL Server and data directory configuration.

Do not commit `.env` or real database credentials to GitHub.

### 3. Prepare SQL Server

SQL Server is the project's application database. It is separate from the PostgreSQL service created by Docker Compose.

For the current local Docker setup, each developer must have access to a SQL Server instance on their own machine (or use a shared SQL Server and its network address). If SQL Server is installed locally, configure it as follows:

- Start the SQL Server service.
- Enable **TCP/IP** in SQL Server Configuration Manager.
- Configure SQL Server to listen on TCP port `1433` and restart the SQL Server service.
- Enable **Mixed Mode authentication** if you plan to use the `airflow_user` SQL login below.
- Allow inbound TCP port `1433` through Windows Firewall if the Airflow container cannot connect.

Create the database and login using an account with permission to create databases and logins. The following commands are examples for a local SQL Server setup; run them from PowerShell:

```powershell
sqlcmd -S localhost,1433 -E -C -Q "CREATE DATABASE ElectricityDB"
sqlcmd -S localhost,1433 -E -C -Q "CREATE LOGIN airflow_user WITH PASSWORD='YourPassword', CHECK_POLICY=OFF"
sqlcmd -S localhost,1433 -E -C -d ElectricityDB -Q "CREATE USER airflow_user FOR LOGIN airflow_user; ALTER ROLE db_owner ADD MEMBER airflow_user;"
```

If the database or login already exists, do not run the corresponding creation command again. Use a strong local password in place of `YourPassword`.

### 4. Configure the SQL Server connection in `.env`

Set the connection values to match the SQL Server instance available to the developer. For the default setup where SQL Server runs on the same Windows machine as Docker Desktop, use:

```env
SQL_SERVER=host.docker.internal
SQL_PORT=1433
SQL_DATABASE=ElectricityDB
SQL_USER=airflow_user
SQL_PASSWORD=YourPassword
SQL_DRIVER=ODBC Driver 17 for SQL Server
```

Replace `YourPassword` with the password chosen when creating the SQL login. Do not commit `.env`, share real credentials, or paste passwords into issue reports. Keep `.env.example` as a credential-free template.

**Why are two database services mentioned?**

- **PostgreSQL (Docker Compose):** stores Airflow's internal metadata, such as DAG runs and task states. Docker Compose starts this service automatically.
- **SQL Server (`ElectricityDB`):** stores the project's `Households` and `ElectricityReadings` data. The Airflow tasks connect to this database using the SQL settings above. SQL Server is not included as a service in the current `docker-compose.yml`.

`host.docker.internal` is the hostname that lets a process inside the Airflow container reach a SQL Server running on the Windows host. If you use a shared SQL Server instead, set `SQL_SERVER` to that server's reachable hostname or IP address and make sure its firewall and SQL Server network settings allow the connection.

### 5. Test the SQL Server connection

First, test the SQL login from PowerShell on the host machine:

```powershell
sqlcmd -S localhost,1433 -d ElectricityDB -U airflow_user -P "YourPassword" -C -Q "SELECT DB_NAME() AS DatabaseName, @@SERVERNAME AS ServerName"
```

A successful result should show `ElectricityDB` and the SQL Server instance name. This checks the host-side SQL Server connection. The Airflow container must also be able to reach the same server using the `SQL_SERVER` value in `.env`.

The database schema and tables are created by the project's SQL script and Airflow workflow.

---

## ▶️ Running the Project

### Option A: Run the ETL workflow with Docker and Airflow

This option runs the eight-task database ETL workflow.

**1. Build the Airflow initialization service**

```powershell
docker compose build airflow-init
```

**2. Start the services**

```powershell
docker compose up -d
```

**3. Open the Airflow interface**

Open:

```text
http://localhost:8080
```

Use the credentials configured for your local Airflow environment.

**4. Trigger the DAG**

- Find the `energy_etl` DAG.
- Enable the DAG if it is paused.
- Trigger a new DAG run.
- Monitor the eight tasks in the Graph or Grid view.

The expected task order is:

```text
extract_source
→ clean_data
→ stage_cleaned
→ transform
→ create_schema
→ load
→ verify
→ create_views
```

**5. Stop the services**

```powershell
docker compose down
```

**Docker data directory note:** The Airflow extraction code and Docker volume configuration must point to the same in-container data directory. Confirm that the host `data/raw` directory is mounted at the path expected by the DAG before triggering the workflow.

### Option B: Run the data processing locally

The local entry point is:

```text
main.py
```

It runs the source ingestion and transformation flow according to its configured source directory and then invokes the cleaning process.

Install the core dependencies:

```powershell
pip install -r requirements.txt
```

Run:

```powershell
python main.py
```

The source directory can be configured using the `RAW_SOURCE_DIR` environment variable. The default value is defined in the project code.

**Note:** The local ingestion output and the current cleaning input do not have an identical schema by default. The cleaning module requires an `issues` column in addition to its other required fields. Ensure the input schema satisfies the cleaning module's requirements before running the complete local flow.

### Option C: Run database loading separately

The database loading script is:

```text
src/database/load_data.py
```

It handles the database-oriented preparation, validation, loading, and verification process.

Run the schema script when the database objects have not yet been created:

```powershell
sqlcmd -S localhost -E -C -i src\database\01_create_database.sql
```

Then run the loading script:

```powershell
python src/database/load_data.py
```

The connection settings are read from the environment. When `SQL_USER` is not configured, the script uses Windows Authentication for a local SQL Server connection, as implemented in the code.

The analytical views can be created using:

```powershell
sqlcmd -S localhost -E -C -i src\database\03_analytical_views.sql
```

### Option D: Run forecasting

Install the machine learning dependencies:

```powershell
pip install -r requirements-ml.txt
```

Make sure SQL Server is running and that `ElectricityDB.dbo.ElectricityReadings` contains records for the selected households. The forecasting script obtains its connection through `get_engine()` in `src/database/load_data.py`.

Run the full forecasting program:

```powershell
python src/models/forecasting.py
```

For a smaller test run:

```powershell
python src/models/forecasting.py --houses House_04 --horizons 4 --skip-direct
```

---

## 📊 Data Validation and Expected Results

The current warehouse data contract covers three households.

The following counts represent the expected cleaned records used by the SQL loading validation:

| Household | Raw Rows | Cleaned Rows | Expected SQL Rows |
|---|---:|---:|---:|
| House_01 | 42,434 | 42,432 | 42,432 |
| House_03 | 42,863 | 42,861 | 42,861 |
| House_04 | 34,084 | 34,082 | 34,082 |
| **Total** | **119,381** | **119,375** | **119,375** |

The raw inputs contain two additional duplicate rows per household. The cleaning process removes these duplicates, producing the expected cleaned record counts.

### Verify the SQL Server records

Run:

```powershell
sqlcmd -S localhost -E -C -d ElectricityDB -Q "SELECT household_id, COUNT(*) AS cnt FROM dbo.ElectricityReadings GROUP BY household_id"
```

The expected counts are:

- House_01: 42,432
- House_03: 42,861
- House_04: 34,082

### Verify analytical views

```powershell
sqlcmd -S localhost -E -C -d ElectricityDB -Q "SELECT name FROM sys.views"
```

The expected analytical views are:

- `vw_Household_KPIs`
- `vw_ML_Feature_Store`

### Run additional SQL checks

The following scripts are available for manual execution:

```powershell
sqlcmd -S localhost -E -C -W -i src\database\02_data_quality_checks.sql
sqlcmd -S localhost -E -C -W -i src\database\04_business_insights.sql
```

---

## 🧪 Testing

The forecasting implementation uses chronological train, validation, and test splits and compares model performance with a naive baseline.

Where the project test suite is available, install pytest and run:

```powershell
pip install pytest
python -m pytest tests -q
```

The test command should be used only when the corresponding test files are present in the checked-out repository.

---

## 🛠️ Troubleshooting

| Problem | Possible cause / action |
|---|---|
| Airflow DAG does not appear | Check the DAG file, Airflow logs, Python imports, and Docker volume configuration. |
| Source CSV file is missing | Confirm that the required household files exist in the input directory expected by the DAG. |
| Cleaning fails because a required column is missing | Check the input CSV schema. The current cleaning code expects fields including `timestamp` and `issues`. |
| Airflow cannot find files | Confirm that Docker mounts the host data directory at the same in-container path used by the DAG and cleaning code. |
| SQL Server login fails (`18456`) | Check the SQL login, password, authentication mode, and `.env` values. |
| Database cannot be opened | Confirm that `ElectricityDB` exists and that the configured SQL login has access. |
| Container cannot connect to SQL Server | Check TCP/IP configuration, port `1433`, SQL Server service status, and Windows Firewall rules. |
| Transformation reports a row-count mismatch | Check the source files and compare their cleaned counts with the expected warehouse counts. |
| Forecasting cannot load household data | Confirm that SQL Server is running, `ElectricityDB.dbo.ElectricityReadings` exists, and the connection settings are correct. |
| XGBoost import error | Install the machine learning dependencies using `pip install -r requirements-ml.txt`. |

---

## 📌 Current Project Scope

The current implementation provides:

- Local source data ingestion and transformation modules.
- A data cleaning module for household time-series datasets.
- An eight-task Apache Airflow ETL DAG.
- A SQL Server relational database schema and loading process.
- Data validation and post-load verification.
- SQL analytical views and manual business-insight queries.
- An independent XGBoost forecasting workflow that reads household data from SQL Server and generates evaluation outputs.

The following implementation boundaries are important when running or extending the project:

- Source ingestion through `main.py` is separate from the Airflow DAG.
- The Airflow DAG starts from the CSV files in `data/raw/`.
- The cleaning module requires an `issues` field; the local ingestion output does not add this field automatically.
- Forecasting reads from `dbo.ElectricityReadings` and builds its features in Python; it does not currently query the SQL feature-store view.
- The SQL data quality and business-insight scripts are run manually.
- The Airflow environment and the local forecasting environment use separate dependency sets.

These boundaries describe the current execution structure and help distinguish implemented workflows from components that may be integrated in future development.

---

## 👥 Acknowledgment

This project was developed as part of the **Digital Egypt Pioneers Initiative (DEPI)** graduation capstone.

We would like to thank the instructors and mentors who supported the learning and development process throughout the project.

---
