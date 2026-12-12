# ETL Pipeline Demo

A simple ETL demo that reads fake customer data from a CSV file, cleans it, and loads it into a PostgreSQL database using plain `psycopg2` SQL.

## What it includes

- `etl.py`: extract-transform-load pipeline
- `database.py`: PostgreSQL connection and CRUD methods without SQLAlchemy
- `dashboard.py`: Streamlit dashboard with Matplotlib charts
- `config.py`: database connection configuration via environment variables
- `data/fake_customers.csv`: sample fake customer dataset

## Setup

1. Create a Postgres database and user.

2. Install dependencies:

```bash
cd demos/etl-pipeline
pip install -r requirements.txt
```

3. Set environment variables for your Postgres connection.

PowerShell / Windows CMD:

```powershell
$env:POSTGRES_HOST = 'localhost'
$env:POSTGRES_PORT = '5432'
$env:POSTGRES_DB = 'etl_demo'
$env:POSTGRES_USER = 'postgres'
$env:POSTGRES_PASSWORD = 'postgres'
```

macOS / Linux:

```bash
export POSTGRES_HOST=localhost
export POSTGRES_PORT=5432
export POSTGRES_DB=etl_demo
export POSTGRES_USER=postgres
export POSTGRES_PASSWORD=postgres
```

4. Run the ETL pipeline:

```bash
python etl.py
```

5. Launch the dashboard:

```bash
streamlit run dashboard.py
```

### Try the dashboard without a database

For a CSV-only lesson, skip steps 1, 3 and 4. Install the dependencies in step 2
and launch Streamlit in step 5. No database connection is made on startup.

- **Trace a row:** Compare Alice’s name and email with the source text, then
  check why Carol has no output row. Look at Bob’s signup date and boolean.
- **Tables:** Switch between extracted, cleaned and rejected records. The sample
  reconciles to 10 input rows, 9 cleaned and 1 rejected. Validation does not
  mean a row was written to the database.
- **Patterns:** Compare countries and signup months for cleaned records only.
- **Load:** Optional. Use a disposable demo database only. Preview connects
  and can create missing tables. Load runs the existing upsert and refreshes
  the preview. Neither button is needed for the CSV lesson.

If Streamlit reports `ModuleNotFoundError: No module named 'psycopg2'`, install
the demo dependencies in the same Python environment used to launch Streamlit:

```bash
pip install -r requirements.txt
```

## Database schema

The demo creates two tables:

- `staging_customers` for raw CSV staging data
- `customers` for the cleaned production dataset

## CRUD methods

`database.py` includes:

- `create_customer`
- `get_customer`
- `list_customers`
- `update_customer`
- `delete_customer`

## Notes

- This demo uses plain SQL with `psycopg2`.
- It performs a Postgres `ON CONFLICT` upsert when moving staged rows into `customers`.
- No SQLAlchemy or ORM is used.
