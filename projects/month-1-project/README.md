# Retail Sales Data Processing CLI

A Python command-line application that reads a retail sales CSV file, validates and cleans the data with Pandas, stores the processed records in PostgreSQL, and displays summary reports in the terminal.

**Application flow:** CSV input → validation and cleaning with Pandas → PostgreSQL → summary reports in the terminal.

## Features

- Validates required CSV columns and reports unexpected columns.
- Cleans and validates identifiers, text, categorical values, numeric values, dates, and the optional discount indicator.
- Supports configurable validation lists for categories, payment methods, and locations.
- Logs data-quality issues and processing errors to `app.log`.
- Creates the configured PostgreSQL database, schema, and table when needed.
- Checks for a project-specific ownership marker before reusing an existing target table.
- Transfers processed data to PostgreSQL using `COPY` within a transaction.
- Displays overall sales information and grouped summary reports in the terminal.
- Includes unit tests, PostgreSQL integration tests, and a GitHub Actions CI workflow.

## Technology stack

- **Python:** 3.14
- **PostgreSQL:** 18.6 (the version used locally and by the CI service)
- **Data processing:** Pandas, NumPy
- **Database driver:** Psycopg 3
- **Configuration:** python-dotenv
- **Project and dependency management:** uv
- **Testing:** pytest, pytest-cov, pytest-mock
- **Type checking:** mypy

The exact resolved Python package versions are recorded in [`uv.lock`](uv.lock). The dependency requirements are defined in [`pyproject.toml`](pyproject.toml).

## Project structure

month-1-project/
├── benchmarks/
│   ├── benchmark_csv_vs_binary_copy.py
│   ├── benchmark_csv_vs_binary_copy_results.csv
│   └── benchmark_csv_vs_binary_copy_results_summary.csv
├── src/
│   └── month_1_project/
│       ├── __init__.py
│       ├── cli.py
│       ├── database.py
│       ├── logger_config.py
│       ├── main.py
│       └── process_column.py
├── test/
│   ├── test_cli.py
│   ├── test_database.py
│   ├── test_database_integration.py
│   ├── test_main.py
│   └── test_process_column.py
├── .env.example
├── .gitignore
├── .python-version
├── DESIGN_DECISIONS.md
├── pyproject.toml
├── README.md
├── SCHEMA.md
└── uv.lock

## Requirements

Before running the application, make sure you have:

- Python 3.14 or newer.
- [uv](https://docs.astral.sh/uv/getting-started/installation/) installed.
- A running PostgreSQL server that the application can connect to.
- A PostgreSQL role with permission to create the project database if it does not already exist, and to create and use the project's schema and table.

The project is configured for Python 3.14 in `.python-version` and has been developed with PostgreSQL 18.6.

## Installation

Clone the repository and move into the project directory:

```bash
git clone <repository-url>
cd gen-ai-journey/projects/month-1-project
```

Install the project and its development dependencies from the lock file:

```bash
uv sync --locked --all-groups
```

This creates the project environment and installs the dependencies required to run the application and its tests.

## Configuration

The application reads its PostgreSQL connection settings from environment variables. A sample configuration is provided in `.env.example`.

Create your local `.env` file by copying the example:

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

**macOS / Linux**

```bash
cp .env.example .env
```

Open `.env` and replace the sample `DB_PASSWORD` value with the password for your PostgreSQL user. Adjust the other values if your PostgreSQL connection uses different settings.

| Variable | Purpose | Default used by the application |
|---|---|---|
| `DB_HOST` | PostgreSQL server host | `localhost` |
| `DB_PORT` | PostgreSQL server port | `5432` |
| `DB_USER` | PostgreSQL username | `postgres` |
| `DB_PASSWORD` | Password for the PostgreSQL user | No default; provide the password required by your server |
| `DB_MAINTENANCE_NAME` | Existing database used to check for and create the project database | `postgres` |

The project database name is configured in `src/month_1_project/database.py`, not in `.env`.

| PostgreSQL object | Name |
|---|---|
| Database | `project_retail_sales_db` |
| Schema | `retail_sales` |
| Table | `sales_transactions` |

The application checks whether the project database exists and creates it if necessary. The PostgreSQL role must be able to connect to the maintenance database and have the `CREATEDB` privilege when database creation is required. It also needs permission to create and use the project schema and table.

Keep `.env` and its credentials out of version control. The repository includes `.env.example` as a configuration template; do not replace it with your actual credentials.

## Running the application

From the project root, run:

```bash
uv run month-1-project path/to/retail_store_sales.csv
```

The application accepts the following command-line arguments:

| Argument | Description |
|---|---|
| `csv_file` | Required positional argument: path to the input CSV file. |
| `-c`, `--categories` | One or more category values accepted during validation. |
| `-p`, `--payment_methods` | One or more payment-method values accepted during validation. |
| `-l`, `--locations` | One or more location values accepted during validation. |

For example, you can supply custom validation values:

```bash
uv run month-1-project path/to/retail_store_sales.csv --categories "Electric household essentials" Furniture Food --payment_methods Cash "Digital Wallet" "Credit Card" --locations Online "In-store"
```

Values containing spaces should be enclosed in quotes. Blank entries and duplicate values are removed before validation.

If an allowed-value list is omitted or contains only blank values, the application asks what you would like to do:

- `custom` — enter a comma-separated list of values.
- `default` — use the project's default list.
- `exit` — stop the program.

The default validation values are:

| Argument | Default values |
|---|---|
| `--categories` | `Electric household essentials`, `Furniture`, `Food`, `Milk Products`, `Butchers`, `Beverages`, `Computers and electric accessories`, `Patisserie` |
| `--payment_methods` | `Cash`, `Digital Wallet`, `Credit Card` |
| `--locations` | `Online`, `In-store` |

To see the command-line help:

```bash
uv run month-1-project --help
```

## CSV input requirements

The CSV must contain the following required headers:

- `Transaction ID`
- `Customer ID`
- `Category`
- `Item`
- `Price Per Unit`
- `Quantity`
- `Total Spent`
- `Payment Method`
- `Location`
- `Transaction Date`

`Discount Applied` is the only optional column. Its header may be absent, but the file must contain at least one data row. A CSV containing only its headers is treated as having no data to process.

Column names are matched without regard to letter case, and surrounding whitespace in headers is removed. Unexpected columns are reported and dropped before database transfer.

Some important validation rules:

- `Transaction ID` and `Customer ID` must contain non-empty string values. `Transaction ID` must also be unique; duplicate customer IDs are allowed.
- `Category`, `Payment Method`, and `Location` are checked against the values supplied through the command line or selected from the defaults.
- Item values are trimmed. Missing, blank, and non-string values are reported and converted to missing values; processing continues.
- `Price Per Unit` and `Total Spent` accept zero and positive numeric values. `Quantity` must be a positive whole number.
- Numeric values are not rounded, and missing numeric values are not reconstructed.
- `Transaction Date` accepts the supported year-first date formats.
- Missing or invalid values outside the two ID columns are generally converted to missing values and logged so processing can continue.
- `Discount Applied` accepts boolean text values such as `true`, `false`, `yes`, `no`, `t`, `f`, `y`, and `n`, without regard to case.

Pandas infers column types when reading the CSV. Identifiers that contain only digits may therefore be interpreted as numeric values and rejected by the strict ID validation. Use text-style identifiers, such as `T0001` and `C0001`, to ensure they are read as strings.

For complete column-by-column validation rules, supported date-format examples, PostgreSQL data types, and constraints, see [`SCHEMA.md`](SCHEMA.md).

## Logging and database behaviour

The application writes logs to `app.log` in the current working directory. The log records data-quality issues, affected row information where available, and relevant processing or database errors. Fatal conditions are also reported in the terminal.

When the target table does not exist, the application creates the configured schema and table. Before reusing an existing table, the application checks that it is owned by the configured PostgreSQL user and has the project's ownership marker. This helps prevent the application from replacing data in an unrelated table with the same name. If the existing table cannot be verified as belonging to the project, the application refuses to replace it.

When the existing table is verified as belonging to the project, its current rows are truncated and replaced with the newly processed data. The transfer runs in a transaction, so a failed transfer is rolled back rather than leaving a partially loaded table.

**Running the application again with another CSV replaces the rows in the managed target table; it does not append to the previous import.** This is deliberate: the application cannot determine whether a new CSV contains additional records or represents a separate dataset. Replacing the previous records ensures that each run generates summaries based only on the current input.

## Summary reports

After a successful data transfer, summary reports are displayed in the terminal. They include:

- Total transactions, total sales revenue, and total quantity sold, with counts of the valid rows used for the revenue and quantity totals.
- The top three customers by total quantity purchased.
- The frequency of each payment method.
- The top three transaction dates by revenue.
- The most-sold item or tied items in each category, based on total quantity sold.

## Tests, coverage, and type checking

The project includes unit tests and PostgreSQL integration tests. Run the full test suite from the project root:

```bash
uv run --locked pytest
```

The integration tests connect to PostgreSQL and create and remove test databases named `test_project_retail_sales_db` and `temporary_test_project_retail_sales_db`. Run the integration tests only against a PostgreSQL instance where these names are reserved for testing and can safely be created and dropped. The configured PostgreSQL user needs the required database privileges.

To run the tests with branch coverage and display any missing lines:

```bash
uv run --locked pytest --cov=src/month_1_project --cov-branch --cov-report=term-missing
```

To apply the same minimum coverage threshold used by CI:

```bash
uv run --locked pytest --cov=src/month_1_project --cov-branch --cov-report=term-missing --cov-fail-under=80
```

The latest local test run showed **99% overall coverage**, exceeding the project requirement of more than 80%. The CI workflow enforces an 80% minimum coverage threshold.

To run static type checks on `src/` with mypy:

```bash
uv run --locked mypy
```

## Continuous integration

The GitHub Actions workflow is located at `.github/workflows/month-1-ci.yml` at the repository root. It runs automatically on pushes and pull requests that touch `projects/month-1-project/` or the workflow file.

The workflow:

1. Checks out the repository and sets up the Python version specified in `.python-version`.
2. Starts a temporary PostgreSQL 18.6 service for the integration tests.
3. Sets up uv and installs the project and development dependencies using `uv.lock`.
4. Runs static type checks on `src/` with `mypy`.
5. Runs the complete pytest suite with branch coverage enabled.
6. Fails the job if total coverage is below 80%.

The PostgreSQL service and its credentials are temporary and belong to the CI environment; they are separate from your local `.env` configuration.

## Dataset

This project was developed and tested against the [Retail Store Sales Dirty for Data Cleaning](https://www.kaggle.com/datasets/ahmedmohamed2003/retail-store-sales-dirty-for-data-cleaning) dataset by `ahmedmohamed2003` on Kaggle. The CSV file is not committed to this repository; download it from Kaggle to run the CLI against it.

## Design decisions

For the reasoning behind key architectural choices, rejected alternatives, technical trade-offs, and testing strategy, see [`DESIGN_DECISIONS.md`](DESIGN_DECISIONS.md).