# CSV and Database Schema

This document describes the CSV columns accepted by the project, the validation and cleaning applied to each column, and the PostgreSQL table used to store the processed data.

## 1. CSV input

The program reads the input file with `pandas.read_csv()`. It trims surrounding whitespace from column headings and matches known headings without regard to letter case. Recognized headings are then renamed to the project's canonical names shown below.

A **required column** means that its header must be present in the CSV. It does not necessarily mean that every cell in that column must contain a value. For example, `Item` is a required header, but individual `Item` values may be missing and are retained as missing values.

### Required columns

| CSV column | Expected content | Validation and cleaning | Missing or invalid values |
|---|---|---|---|
| `Transaction ID` | Text identifier | Every value must be a string. Surrounding whitespace is removed, and the resulting values must be unique. Duplicate checking happens after trimming. | A non-string, missing, or blank value, or a duplicate ID, stops processing. |
| `Customer ID` | Text identifier | Every value must be a string. Surrounding whitespace is removed. Duplicate customer IDs are allowed. | A non-string, missing, or blank value stops processing. |
| `Category` | Category label | Compared against the values supplied through `--categories`. Matching ignores case after title-case normalization and surrounding whitespace; the accepted value is stored using the spelling from the configured list. | Missing, blank, non-string, or unrecognized values are converted to missing values and logged. Processing continues. |
| `Item` | Text description or item name | String values are trimmed. | Missing, blank, and non-string values are converted to missing values and logged. Processing continues. The column header itself is required. |
| `Price Per Unit` | Numeric value | Numeric values and numeric strings are accepted. Zero and positive values are allowed. Fractional values are retained; values are not rounded. | Missing, non-numeric, Boolean, infinite, or negative values are converted to missing values and logged. Processing continues. |
| `Quantity` | Positive whole-number quantity | Numeric values and numeric strings are accepted when their value is a positive whole number. The processed column uses Pandas nullable `Int64` dtype. | Missing, non-numeric, Boolean, infinite, zero, negative, or fractional values are converted to missing values and logged. Processing continues. |
| `Total Spent` | Numeric transaction amount | Numeric values and numeric strings are accepted. Zero and positive values are allowed. Fractional values are retained; values are not rounded. This column is validated independently: it is not compared against or recalculated from `Price Per Unit` and `Quantity`. | Missing, non-numeric, Boolean, infinite, or negative values are converted to missing values and logged. Processing continues. |
| `Payment Method` | Payment method label | Compared against the values supplied through `--payment_methods`. Matching ignores case after title-case normalization and surrounding whitespace; accepted values retain the configured spelling. | Missing, blank, non-string, or unrecognized values are converted to missing values and logged. Processing continues. |
| `Location` | Transaction location label | Compared against the values supplied through `--locations`. Matching ignores case after title-case normalization and surrounding whitespace; accepted values retain the configured spelling. | Missing, blank, non-string, or unrecognized values are converted to missing values and logged. Processing continues. |
| `Transaction Date` | Date | Parsed using the supported year-first formats listed below. Surrounding whitespace is removed from string values. The processed Pandas column uses `datetime64[s]`. | Missing, blank, or unparseable values become `NaT` and are logged. Processing continues. |

### Optional column

| CSV column | Expected content | Validation and cleaning | Missing or invalid values |
|---|---|---|---|
| `Discount Applied` | Boolean indicator | Values are trimmed and compared case-insensitively. Accepted values are `true`, `false`, `t`, `f`, `yes`, `no`, `y`, and `n`; numeric flags such as `1` and `0` are not in the accepted set. These are converted to Boolean values using Pandas nullable `boolean` dtype. | Missing, blank, or unrecognized values become missing values and are logged. If the entire column is absent, the program logs a warning and adds it as a missing column before database transfer. |

### Supported `Transaction Date` formats

The date parser attempts the following exact formats:

- `%Y-%m-%d` — for example, `2026-02-17`
- `%Y/%m/%d` — for example, `2026/02/17`
- `%Y.%m.%d` — for example, `2026.02.17`
- `%Y %b %d` — for example, `2026 Feb 17`
- `%Y %B %d` — for example, `2026 February 17`
- `%y %b %d` — for example, `26 Feb 17`
- `%y %B %d` — for example, `26 February 17`
- `%y-%m-%d` — for example, `26-02-17`
- `%y/%m/%d` — for example, `26/02/17`

In these formats, `%Y` represents a four-digit year, `%y` a two-digit year, `%m` the month number, `%b` an abbreviated month name, `%B` a full month name, and `%d` the day of the month. Two-digit years are interpreted using Python's `strptime` convention: `00`–`68` map to 2000–2068, and `69`–`99` map to 1969–1999.

Other date layouts are not included in the parser's supported format list and will be treated as unparseable.

### Default validation lists

The lists used to validate categorical values can be supplied through the command line. When the user chooses the project defaults, the default values are:

| Argument | Default values |
|---|---|
| `-c`, `--categories` | `Electric household essentials`, `Furniture`, `Food`, `Milk Products`, `Butchers`, `Beverages`, `Computers and electric accessories`, `Patisserie` |
| `-p`, `--payment_methods` | `Cash`, `Digital Wallet`, `Credit Card` |
| `-l`, `--locations` | `Online`, `In-store` |

The command-line lists are cleaned before validation: surrounding whitespace is removed, blank entries are discarded, and duplicate entries are removed without changing the first retained entry's spelling. If a list is not provided or contains only blank entries, the program asks the user to choose custom values, use the defaults, or exit.

## 2. Column-level and file-level rules

- All ten required headers must be present. `Discount Applied` is the only optional header. The file must also contain at least one parsed data row. A CSV containing only its header is rejected before required-header validation because `pd.read_csv()` produces a DataFrame with zero rows, making `data.empty` true.
- A present column containing only blank cells is not, by itself, considered an empty DataFrame when parsed data rows exist. Those blank cells are handled according to that column's validation rules: blank `Transaction ID` or `Customer ID` values stop processing, while blank values in other columns are converted to missing values and logged.
- Additional columns are logged and dropped; they are not transferred to PostgreSQL.
- `Transaction ID` and `Customer ID` are strict string columns. Since the program relies on Pandas type inference when reading the CSV, values that look numeric may be inferred as numbers and rejected. Ensure identifiers are represented in a way that `read_csv()` loads them as text.
- Invalid cell values in columns other than the two ID columns do not normally stop the run. They are logged and replaced with missing values so that the remaining data can be processed.
- The program does not attempt to reconstruct missing numeric values.
- Numeric values are not rounded during cleaning.

## 3. PostgreSQL destination

The project creates and uses the following database objects:

| Object | Name |
|---|---|
| Database | `project_retail_sales_db` |
| Schema | `retail_sales` |
| Table | `sales_transactions` |

The table is created with the following column definitions and constraints:

| PostgreSQL column | PostgreSQL type | Constraint / nullability |
|---|---|---|
| `transaction_id` | `TEXT` | `PRIMARY KEY` (unique and not null) |
| `customer_id` | `TEXT` | `NOT NULL` |
| `category` | `TEXT` | Nullable |
| `item` | `TEXT` | Nullable |
| `price_per_unit` | `NUMERIC` | `CHECK (price_per_unit >= 0)`; nullable |
| `quantity` | `INTEGER` | `CHECK (quantity > 0)`; nullable |
| `total_spent` | `NUMERIC` | `CHECK (total_spent >= 0)`; nullable |
| `payment_method` | `TEXT` | Nullable |
| `location` | `TEXT` | Nullable |
| `transaction_date` | `DATE` | Nullable |
| `discount_applied` | `BOOLEAN` | Nullable |

The database constraints align with the numeric rules: zero is permitted for `price_per_unit` and `total_spent`, while `quantity` must be greater than zero. The SQL columns are nullable unless a constraint shown above prevents nulls; in particular, a missing processed value can be stored as SQL `NULL` in the nullable columns.

The processed DataFrame is transferred in the column order shown above using PostgreSQL `COPY`. The application checks that an existing target table is marked as belonging to this project before reusing it. When the existing table passes that ownership check, its rows are truncated and replaced with the newly processed data. The program refuses to replace an existing table that it cannot verify as its own.

## 4. Error handling summary

| Condition | Program behaviour |
|---|---|
| CSV has no data rows | Stops processing. |
| Required CSV header is missing | Logs an error and stops processing. |
| Optional `Discount Applied` header is missing | Logs a warning, adds the column as missing, and continues. |
| Unexpected CSV header is present | Logs a warning, drops the extra column, and continues. |
| `Transaction ID` or `Customer ID` contains a non-string, missing, or blank value | Logs an error and stops processing. |
| `Transaction ID` contains duplicates after trimming | Logs an error and stops processing. |
| Other column values are missing or fail their validation rules | Logs the affected rows/values, converts the values to missing, and continues. |
| PostgreSQL rejects the transfer or a database operation cannot proceed | Stops the operation and reports the database error; details for handled transfer and constraint errors are written to `app.log`. |

The application writes its log to `app.log` in the current working directory. The processing functions report row-level validation problems in the log, while fatal conditions are also surfaced to the terminal.
