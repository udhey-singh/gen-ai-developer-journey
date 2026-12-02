import psycopg
from psycopg import sql
import os
from dotenv import load_dotenv
import pandas as pd
import logging
from month_1_project import logger_config

logger = logging.getLogger(__name__)

load_dotenv()

HOST:str = os.getenv("DB_HOST", "localhost")
PORT:int = int(os.getenv("DB_PORT", "5432"))
USER:str = os.getenv("DB_USER", "postgres")
PASSWORD:str | None = os.getenv("DB_PASSWORD")
MAINTENANCE_NAME:str = os.getenv("DB_MAINTENANCE_NAME", "postgres")
DATABASE:str = "project_retail_sales_db"
SCHEMA:str = "retail_sales"
TABLE:str = "sales_transactions"
APP_MARKER:str = "managed-by=gen-ai-journey/month-1-project;version=1"



def table_format(
    summary: dict, message: str, column: list[str], summary_key: str, formats: dict
) -> None:
    """formats the data into a tabular format using pandas"""
    summary_rows = summary[summary_key]
    print(f"\n{message}")

    if summary_rows:

        valid_rows = summary_rows[0][0]

        rows = pd.DataFrame(
            [row[1:] for row in summary_rows],
            columns=column,
        )

        print(f"Valid rows: {valid_rows:,}")
        print(rows.to_string(index=False, formatters=formats))
    else:
        print("No valid data available.")


def check_ownership(conn: psycopg.Connection) -> bool:
    """checks the ownership of a table with the help of marker in a specific schema"""
    ownership_check_query = """
    SELECT
        c.relowner = r.oid AS owned_by_current_user,
        obj_description(c.oid, 'pg_class') AS application_marker,
        c.relkind
    FROM pg_class AS c
    JOIN pg_namespace AS n
        ON n.oid = c.relnamespace
    JOIN pg_roles AS r
        ON r.rolname = current_user
    WHERE n.nspname = %s
    AND c.relname = %s;
    """
    with conn.cursor() as cur:
        cur.execute(ownership_check_query, (SCHEMA, TABLE))
        result = cur.fetchone()

    if result is None:
        create_table = True
    else:
        owned_by_current_user, application_marker, relkind = result

        if (
            not owned_by_current_user
            or application_marker != APP_MARKER
            or relkind != "r"
        ):
            raise SystemExit(
                """The existing sales object is not verified as belonging 
                            to this application. Refusing to replace it."""
            )
        create_table = False

    return create_table


def connect_db(db: str, *, autocommit: bool = False) -> psycopg.Connection:
    """
    Establishes a connection to the specified PostgreSQL database.

    Uses the configured connection settings and the requested autocommit
    mode. Returns the connection object if the connection is successful.

    Args:
        db: Name of the database to connect to.
        autocommit: Whether to enable automatic transaction commits.
            Defaults to False.

    Returns:
        An active PostgreSQL connection.

    Raises:
        SystemExit: If a connection cannot be established due to an
            operational error.
    """
    try:
        connection = psycopg.connect(
            dbname=db,
            host=HOST,
            user=USER,
            password=PASSWORD,
            port=PORT,
            autocommit=autocommit,
            connect_timeout=3,
        )
        return connection
    except psycopg.OperationalError:
        raise SystemExit(
            """Unable to connect to PostgreSQL. Check that the server is running and the connection settings, 
                        including the username and password, are correct."""
        )


def ensure_database_exists() -> None:
    """
    Ensures that the configured PostgreSQL database exists.

    Connects to the PostgreSQL maintenance database with autocommit enabled
    and checks whether the target database exists. If it does not exist,
    creates it using the configured database name.

    Returns:
        None.

    Raises:
        SystemExit: If the database cannot be created due to insufficient
            privileges or an operational error occurs.
    """
    with connect_db(MAINTENANCE_NAME, autocommit=True) as conn:

        with conn.cursor() as cur:

            try:
                cur.execute(
                    "SELECT 1 FROM pg_database WHERE datname = %s;", (DATABASE,)
                )
                result = cur.fetchone()
                if not result:

                    try:
                        cur.execute(
                            sql.SQL("CREATE DATABASE {}").format(
                                sql.Identifier(DATABASE)
                            )
                        )
                    except psycopg.errors.InsufficientPrivilege:

                        raise SystemExit(
                            "The configured PostgreSQL user does not have permission to create a database. Please use an account with the required privileges."
                        )
            except psycopg.OperationalError:
                raise SystemExit(
                    "An operational error occurred while working with the database. Check that PostgreSQL is running and try again."
                )


def transfer_data(data: pd.DataFrame) -> None:
    """
    Transfers cleaned sales data into the configured PostgreSQL database.

    Ensures the target database exists, establishes a connection, and checks
    ownership of the target table. If the table does not exist, creates the
    schema (if necessary), creates the table, and adds the application marker.
    If the table already belongs to the application, truncates it before
    transferring the new data.

    Uses PostgreSQL COPY FROM STDIN to transfer the DataFrame within a
    transaction, ensuring that failed transfers are rolled back.

    Args:
        data: Cleaned sales DataFrame with columns in the expected order.

    Returns:
        None.

    Raises:
        SystemExit: If an existing database object cannot be verified as
            belonging to the application also If a handled database, permission, connection, or data
            transfer error occurs.
    """
    ensure_database_exists()

    try:
        with connect_db(DATABASE,autocommit=False) as conn:

            create_table:bool = check_ownership(conn)

            with conn.cursor() as cur:

                if create_table:

                    cur.execute(
                        sql.SQL("CREATE SCHEMA IF NOT EXISTS {};").format(
                            sql.Identifier(SCHEMA)
                        )
                    )
                    cur.execute(
                        sql.SQL(""" CREATE TABLE {} (
                                                transaction_id TEXT PRIMARY KEY,
                                                customer_id TEXT NOT NULL,
                                                category TEXT,
                                                item TEXT,
                                                price_per_unit NUMERIC CHECK (price_per_unit >= 0),
                                                quantity INTEGER CHECK (quantity > 0),
                                                total_spent NUMERIC CHECK (total_spent >= 0),
                                                payment_method TEXT,
                                                location TEXT,
                                                transaction_date DATE,
                                                discount_applied BOOLEAN);""").format(
                            sql.Identifier(SCHEMA, TABLE)
                        )
                    )
                    cur.execute(
                        sql.SQL("COMMENT ON TABLE {} IS {};").format(
                            sql.Identifier(SCHEMA, TABLE),
                            sql.Literal(APP_MARKER),
                        )
                    )

                else:

                    cur.execute(
                        sql.SQL(" TRUNCATE TABLE {};").format(
                            sql.Identifier(SCHEMA, TABLE)
                        )
                    )

                with cur.copy(
                    sql.SQL(
                        """COPY {} (transaction_id,customer_id,category,item,price_per_unit,quantity,total_spent,payment_method,location,transaction_date,discount_applied) FROM STDIN WITH (FORMAT CSV, NULL '')"""
                    ).format(sql.Identifier(SCHEMA, TABLE))
                ) as copy:
                    data.to_csv(
                        copy,
                        index=False,
                        header=False,
                        na_rep="",
                        chunksize=10_000,
                        date_format="%Y-%m-%d",
                        lineterminator="\n",
                    )
    except psycopg.errors.DuplicateTable:
        raise SystemExit(
    f"Another table with name {TABLE} already exists inside {SCHEMA} "
    "schema and program cannot create a table for own work, please "
    "either change the existing table name or the name which the "
    "program uses and re-try, no data is changed "
)
    except psycopg.errors.DataError:
        logger.exception("transfer_data: Data transfer failed.")
        raise SystemExit("The database rejected the processed data during transfer. This may indicate a mismatch between the data and database schema. No changes were committed. Check app.log for details.")
    except psycopg.errors.IntegrityError:
        logger.exception("transfer_data: Database constraint violation.")
        raise SystemExit(
            "The database rejected the data because a database constraint "
            "was violated. No changes were committed. Check app.log for details."
        )
    except psycopg.errors.InsufficientPrivilege:
        raise SystemExit(
            "The configured PostgreSQL user lacks the privileges "
            "required for this database operation. Check the user's "
            "permissions on the target schema and table."
        )
    except psycopg.OperationalError:
        raise SystemExit(
            "An operational error occurred while working with the database. Check that PostgreSQL is running and try again."
        )


def generate_summary() -> dict[str,list[tuple]]:
    
    summary_results: dict[str, list[tuple]] = {}

    try:
        with connect_db(DATABASE, autocommit=True) as conn:

            with conn.cursor() as cur:

                # Total sales and total number of products sold based on non missing values out of total transactions

                cur.execute(sql.SQL("""SELECT
                        COUNT(transaction_id) AS total_transactions,
                        SUM(total_spent) AS total_sales,
                        COUNT(total_spent) AS valid_revenue_rows,
                        SUM(quantity) AS total_quantity,
                        COUNT(quantity) AS valid_quantity_rows
                        FROM {};
                """).format(sql.Identifier(SCHEMA, TABLE)))

                summary_results["overall"] = cur.fetchall()

                # Top 3 customer with highest number of products purchased

                cur.execute(sql.SQL("""
                    SELECT
                    SUM(COUNT(*)) OVER () AS valid_rows,
                    customer_id,
                    SUM(quantity) AS total_purchase
                    FROM {}
                    WHERE quantity IS NOT NULL
                    GROUP BY customer_id
                    ORDER BY total_purchase DESC, customer_id DESC
                    LIMIT 3;
                """).format(sql.Identifier(SCHEMA, TABLE)))

                summary_results["top_3_customers_with_most_purchases"] = cur.fetchall()

                # Frequency of each payment method based on number of transactions

                cur.execute(sql.SQL("""
                    SELECT
                        SUM(COUNT(*)) OVER () AS valid_rows,
                        payment_method,
                        COUNT(*) AS frequency
                    FROM {}
                    WHERE payment_method IS NOT NULL
                    GROUP BY payment_method
                    ORDER BY frequency DESC,payment_method DESC;
                """).format(sql.Identifier(SCHEMA, TABLE)))

                summary_results["frequency_of_each_payment_method"] = cur.fetchall()

                # Top 3 date with most sales based on total spent

                cur.execute(sql.SQL("""
                    SELECT
                        SUM(COUNT(*)) OVER () AS valid_rows,
                        transaction_date,
                        SUM(total_spent) AS sales
                    FROM {}
                    WHERE transaction_date IS NOT NULL
                    AND total_spent IS NOT NULL
                    GROUP BY transaction_date
                    ORDER BY sales DESC,transaction_date DESC
                    LIMIT 3;
                """).format(sql.Identifier(SCHEMA, TABLE)))

                summary_results["days_with_most_sales"] = cur.fetchall()

                # Most sold item of each category based on number of products sold

                cur.execute(sql.SQL("""
                    WITH ranked_items AS (
                        SELECT
                            SUM(COUNT(*)) OVER () AS valid_rows,
                            category,
                            item,
                            SUM(quantity) AS total_quantity,
                            RANK() OVER (
                                PARTITION BY category
                                ORDER BY SUM(quantity) DESC
                            ) AS category_item_rank
                        FROM {}
                        WHERE category IS NOT NULL
                        AND item IS NOT NULL
                        AND quantity IS NOT NULL
                        GROUP BY category, item
                    )
                    SELECT
                        valid_rows,
                        category,
                        item,
                        total_quantity
                    FROM ranked_items
                    WHERE category_item_rank = 1
                    ORDER BY category DESC,item DESC ; 
                """).format(sql.Identifier(SCHEMA, TABLE)))

                summary_results["most_sold_items_per_category"] = cur.fetchall()
                return summary_results

    except psycopg.OperationalError:
        raise SystemExit(
            """An operational error occurred while working with the database. 
                Check that PostgreSQL is running and try again."""
        )


def display_summary(summary: dict) -> None:
    """uses table_format function to display summary data in tabular format"""
    
    overall = summary["overall"][0]

    total_revenue = (
    f"{overall[1]:,.2f}"
    if overall[1] is not None
    else "No valid data available."
    )
    total_quantity = (
        f"{overall[3]:,}"
        if overall[3] is not None
        else "No valid data available."
    )

    print(
        f"\nTotal number of transactions: {overall[0]:,}\n"
        f"\nTotal sales revenue: {total_revenue}\n"
        f"Based on {overall[2]:,} valid rows out of {overall[0]:,} transactions.\n"
        f"\nTotal number of products sold: {total_quantity}\n"
        f"Based on {overall[4]:,} valid rows out of {overall[0]:,} transactions."
    )

    table_format(
        summary=summary,
        message="TOP 3 CUSTOMERS BY PRODUCTS PURCHASED",
        column=["Customer ID", "Total Products Purchased"],
        summary_key="top_3_customers_with_most_purchases",
        formats={"Total Products Purchased": lambda x: f"{x:,}"},
    )

    table_format(
        summary=summary,
        message="FREQUENCY OF EACH PAYMENT METHOD",
        column=["Payment Method", "Frequency"],
        summary_key="frequency_of_each_payment_method",
        formats={"Frequency": lambda x: f"{x:,}"},
    )

    table_format(
        summary=summary,
        message="TOP 3 DATES BY REVENUE",
        column=["Date", "Revenue"],
        summary_key="days_with_most_sales",
        formats={"Revenue": lambda x: f"{x:,.2f}"},
    )

    table_format(
        summary=summary,
        message="MOST-SOLD ITEM(S) PER CATEGORY",
        column=["Category", "Item", "Total Quantity Sold"],
        summary_key="most_sold_items_per_category",
        formats={"Total Quantity Sold": lambda x: f"{x:,}"},
    )
