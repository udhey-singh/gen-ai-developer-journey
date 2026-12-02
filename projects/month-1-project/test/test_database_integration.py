import pytest
from month_1_project import database
from psycopg import sql
import pandas as pd
from decimal import Decimal
from datetime import date
from uuid import uuid4

COLUMNS= ["Transaction ID",
        "Customer ID",
        "Category",
        "Item",
        "Price Per Unit",
        "Quantity",
        "Total Spent",
        "Payment Method",
        "Location",
        "Transaction Date",
        "Discount Applied"]
FIRST_DATA = [
    (
        "T1001", "C101", "Electronics", "Headphones",
        Decimal("25.0"), 2, Decimal("50.0"),
        "Credit Card", "Online", date(2025, 1, 5), False
    ),
    (
        "T1002", "C102", "Clothing", None,
        Decimal("10.0"), 3, Decimal("25.0"),
        "Cash", "In-store", date(2025, 1, 6), True
    ),
    (
        "T1003", "C103", "Food", "Coffee",
        Decimal("8.5"), 4, Decimal("34.0"),
        "UPI", "Online", date(2025, 1, 7), False
    ),
]
SECOND_DATA = [
    (
        "T2001", "C201", "Electronics", "Keyboard",
        Decimal("45.0"), 1, Decimal("45.0"),
        "Cash", "In-store", date(2025, 2, 1), False
    ),
    (
        "T2002", "C202", "Clothing", "Jacket",
        Decimal("60.0"), 2, Decimal("120.0"),
        "UPI", "Online", date(2025, 2, 2), False
    ),
]
SUMMARY_DATA = [
    (
        "T1001", "C101", "Electronics", "Keyboard",
        Decimal("10.00"), 4, Decimal("40.00"),
        "Cash", "Online", date(2025, 1, 1), False
    ),
    (
        "T1002", "C101", "Electronics", "Mouse",
        Decimal("5.00"), 4, Decimal("20.00"),
        "UPI", "Online", date(2025, 1, 2), False
    ),
    (
        "T1003", "C102", "Electronics", "Keyboard",
        Decimal("10.00"), 3, Decimal("30.00"),
        "Cash", "In-store", date(2025, 1, 1), False
    ),
    (
        "T1004", "C102", "Clothing", "Jacket",
        Decimal("20.00"), 3, Decimal("55.00"),
        "Credit Card", "Online", date(2025, 1, 3), True
    ),
    (
        "T1005", "C104", "Clothing", "Jacket",
        Decimal("20.00"), 5, Decimal("100.00"),
        "Cash", "In-store", date(2025, 1, 4), False
    ),
    (
        "T1006", "C103", "Clothing", "Shoes",
        Decimal("15.00"), 5, Decimal("75.00"),
        "UPI", "Online", date(2025, 1, 4), False
    ),
    (
        "T1007", "C105", "Food", "Coffee",
        Decimal("10.00"), 2, Decimal("20.00"),
        "Cash", "Online", date(2025, 1, 2), False
    ),
    (
        "T1008", "C101", "Food", "Tea",
        Decimal("5.00"), None, Decimal("15.00"),
        "UPI", "Online", date(2025, 1, 5), True
    ),
    (
        "T1009", "C106", "Food", "Coffee",
        Decimal("10.00"), 3, None,
        "Credit Card", "In-store", date(2025, 1, 5), False
    ),
    (
        "T1010", "C107", "Electronics", "Mouse",
        Decimal("5.00"), 3, Decimal("15.00"),
        "Credit Card", "Online", date(2025, 1, 3), False
    ),
    (
        "T1011", "C110", "Clothing", "Jacket",
        Decimal("15.00"), 2, Decimal("30.00"),
        None, "In-store", date(2025, 1, 6), False
    ),
    (
        "T1012", "C108", None, "Table",
        Decimal("10.00"), 1, Decimal("10.00"),
        "Credit Card", "In-store", date(2025, 1, 6), False
    ),
    (
        "T1013", "C109", "Clothing", "Shoes",
        Decimal("16.00"), 5, Decimal("80.00"),
        "Cash", "Online", None, False
    ),
    (
        "T1014", "C110", "Food", "Tea",
        Decimal("5.00"), 5, Decimal("25.00"),
        "UPI", "Online", date(2025, 1, 7), False
    ),
    (
        "T1015", "C103", "Food", None,
        Decimal("5.00"), 1, Decimal("5.00"),
        "UPI", "Online", date(2025, 1, 8), False
    ),
]
EXPECTED_SUMMARY = {
    "overall": [(
        15,
        Decimal("520.00"),
        14,
        46,
        14
    )],

    "top_3_customers_with_most_purchases": [
        (14, "C101", 8),
        (14, "C110", 7),
        (14, "C103", 6)
    ],

    "frequency_of_each_payment_method": [
        (14, "UPI", 5),
        (14, "Cash", 5),
        (14, "Credit Card", 4)
    ],

    "days_with_most_sales": [
        (13, date(2025, 1, 4), Decimal("175.00")),
        (13, date(2025, 1, 3), Decimal("70.00")),
        (13, date(2025, 1, 1), Decimal("70.00"))
    ],

    "most_sold_items_per_category": [
        (12, "Food", "Tea", 5),
        (12, "Food", "Coffee", 5),
        (12, "Electronics", "Mouse", 7),
        (12, "Electronics", "Keyboard", 7),
        (12, "Clothing", "Shoes", 10),
        (12, "Clothing", "Jacket", 10)
    ]
}
TEST_DATABASE = "test_project_retail_sales_db"
TEST_SCHEMA = "test_project_retail_sales_cli"
TEST_TABLE = "test_project_sales"
TEST_APP_MARKER = "test_managed-by=gen-ai-journey/month-1-project;version=1"

@pytest.fixture(scope="module")
def patched():
    mp = pytest.MonkeyPatch()

    mp.setattr(database, "DATABASE", TEST_DATABASE)
    mp.setattr(database, "SCHEMA", TEST_SCHEMA)
    mp.setattr(database, "TABLE", TEST_TABLE)
    mp.setattr(database, "APP_MARKER", TEST_APP_MARKER)
    
    yield
    
    mp.undo()   

@pytest.fixture(scope="module")
def create_test_database(patched):
    
    database.ensure_database_exists()

    yield
    
    with database.connect_db(database.MAINTENANCE_NAME,autocommit=True) as conn:
        
        with conn.cursor() as cur:
        
            cur.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(TEST_DATABASE)))


def test_ensure_database_does_not_exists(patched,monkeypatch):

    TEST_DATABASE_CREATION = "temporary_test_project_retail_sales_db"

    monkeypatch.setattr(
        database, "DATABASE", TEST_DATABASE_CREATION
    )

    with database.connect_db(database.MAINTENANCE_NAME,autocommit=True) as conn:

        try:
            with conn.cursor() as cur:

                cur.execute(sql.SQL("DROP DATABASE IF EXISTS {};").format(
                                                            sql.Identifier(TEST_DATABASE_CREATION,)))
                
                cur.execute("SELECT 1 FROM pg_database WHERE datname = %s;", (TEST_DATABASE_CREATION,))

                assert cur.fetchone() is None

                database.ensure_database_exists()

                cur.execute("SELECT 1 FROM pg_database WHERE datname = %s;", (TEST_DATABASE_CREATION,))
                
                assert cur.fetchone() == (1,)

        finally:
            with conn.cursor() as cur:
                cur.execute(sql.SQL("DROP DATABASE IF EXISTS {};").format(sql.Identifier(TEST_DATABASE_CREATION)))

def test_ensure_database_does_exists(create_test_database):


    with database.connect_db(database.MAINTENANCE_NAME,autocommit=True) as conn:

        with conn.cursor() as cur:

            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s;", (TEST_DATABASE,))

            assert cur.fetchone() == (1,)

            database.ensure_database_exists()

            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s;", (TEST_DATABASE,))
            
            assert cur.fetchone() == (1,)

def test_check_ownership_view(create_test_database, monkeypatch):

    view_name = "ownership_view_test"

    monkeypatch.setattr(database, "TABLE", view_name)

    with database.connect_db(TEST_DATABASE, autocommit=True) as conn:

        with conn.cursor() as cur:

            cur.execute(
                sql.SQL("CREATE SCHEMA IF NOT EXISTS {};").format(
                    sql.Identifier(TEST_SCHEMA)
                )
            )

            cur.execute(
                sql.SQL("CREATE VIEW {} AS SELECT 1 AS id;").format(
                    sql.Identifier(TEST_SCHEMA, view_name)
                )
            )

            cur.execute(
                sql.SQL("COMMENT ON VIEW {} IS {};").format(
                    sql.Identifier(TEST_SCHEMA, view_name),
                    sql.Literal(TEST_APP_MARKER),
                )
            )

            cur.execute(
                """
                SELECT
                    c.relowner = r.oid,
                    obj_description(c.oid, 'pg_class'),
                    c.relkind
                FROM pg_class AS c
                JOIN pg_namespace AS n
                    ON n.oid = c.relnamespace
                JOIN pg_roles AS r
                    ON r.rolname = current_user
                WHERE n.nspname = %s
                AND c.relname = %s;
                """,
                (TEST_SCHEMA, view_name),
            )

            assert cur.fetchone() == (True, TEST_APP_MARKER, "v")

        with pytest.raises(
            SystemExit,
            match="not verified as belonging"
        ):
            database.check_ownership(conn)

@pytest.fixture
def ensure_table_not_exist(create_test_database):
    with database.connect_db(TEST_DATABASE,autocommit=True) as conn:
    
            with conn.cursor() as cur:
                
                cur.execute(sql.SQL("CREATE SCHEMA IF NOT EXISTS {};").format(sql.Identifier(TEST_SCHEMA)))
    
                cur.execute(sql.SQL("DROP TABLE IF EXISTS {};").format(sql.Identifier(TEST_SCHEMA,TEST_TABLE)))
    
def test_transfer_data_create_and_insert(ensure_table_not_exist,create_test_database):
        
        with database.connect_db(TEST_DATABASE,autocommit=True) as conn:
        
            with conn.cursor() as cur:
                    
                database.transfer_data(pd.DataFrame(FIRST_DATA,columns=COLUMNS))
                
                cur.execute(sql.SQL("SELECT * FROM {} ORDER BY transaction_id;").format(sql.Identifier(TEST_SCHEMA,TEST_TABLE)))
                result = cur.fetchall()

                assert result == FIRST_DATA

def test_transfer_data_replace_existing(ensure_table_not_exist,create_test_database):
    
    with database.connect_db(TEST_DATABASE,autocommit=True) as conn:
            
        with conn.cursor() as cur:

            database.transfer_data(pd.DataFrame(FIRST_DATA,columns=COLUMNS))
            
            cur.execute(sql.SQL("SELECT * FROM {} ORDER BY transaction_id;").format(sql.Identifier(TEST_SCHEMA,TEST_TABLE)))
            result = cur.fetchall()

            assert result == FIRST_DATA

            database.transfer_data(pd.DataFrame(SECOND_DATA,columns=COLUMNS))

            cur.execute(sql.SQL("SELECT * FROM {} ORDER BY transaction_id;").format(sql.Identifier(TEST_SCHEMA,TEST_TABLE)))
            result =  cur.fetchall()

            assert result == SECOND_DATA

def test_transfer_data_rollback(ensure_table_not_exist,create_test_database):
    
    with database.connect_db(TEST_DATABASE,autocommit=True) as conn:

        with conn.cursor() as cur:

            database.transfer_data(pd.DataFrame(SECOND_DATA,columns=COLUMNS))

            cur.execute(sql.SQL("SELECT * FROM {} ORDER BY transaction_id;").format(sql.Identifier(TEST_SCHEMA,TEST_TABLE)))
            result =  cur.fetchall()

            assert result == SECOND_DATA

            incorrect_data = pd.DataFrame(SECOND_DATA,columns=COLUMNS)
            incorrect_data["Quantity"] = incorrect_data["Quantity"].astype("object")
            incorrect_data.loc[1,"Quantity"] = "not_a_quantity"
            
            with pytest.raises(SystemExit, match="rejected the processed data"):
                database.transfer_data(incorrect_data)

            cur.execute(sql.SQL("SELECT * FROM {} ORDER BY transaction_id;").format(sql.Identifier(TEST_SCHEMA,TEST_TABLE)))
            result =  cur.fetchall()

            assert result == SECOND_DATA

def test_transfer_data_rejects_unmarked_table(create_test_database,ensure_table_not_exist):

    with database.connect_db(TEST_DATABASE, autocommit=True) as conn:

        with conn.cursor() as cur:

            cur.execute(
                sql.SQL("CREATE TABLE {} (id INTEGER);").format(
                    sql.Identifier(TEST_SCHEMA, TEST_TABLE)))

            cur.execute(
                sql.SQL("INSERT INTO {} (id) VALUES (%s);").format(
                    sql.Identifier(TEST_SCHEMA, TEST_TABLE)),(100,))

            with pytest.raises(SystemExit,match="not verified as belonging"):
                database.transfer_data(pd.DataFrame(FIRST_DATA, columns=COLUMNS))

            cur.execute(
                sql.SQL("SELECT id FROM {};").format(sql.Identifier(TEST_SCHEMA, TEST_TABLE)))

            result = cur.fetchall()

            assert result == [(100,)]



def test_transfer_data_creates_missing_schema(
    create_test_database, monkeypatch
):

    missing_schema = f"schema_creation_{uuid4().hex}"

    monkeypatch.setattr(database, "SCHEMA", missing_schema)

    with database.connect_db(TEST_DATABASE, autocommit=True) as conn:

        with conn.cursor() as cur:

            cur.execute(
                "SELECT 1 FROM pg_namespace WHERE nspname = %s;",
                (missing_schema,)
            )

            assert cur.fetchone() is None

    database.transfer_data(
        pd.DataFrame(FIRST_DATA, columns=COLUMNS)
    )
    with database.connect_db(TEST_DATABASE, autocommit=True) as conn:

        with conn.cursor() as cur:

            cur.execute(
                "SELECT 1 FROM pg_namespace WHERE nspname = %s;",
                (missing_schema,)
            )

            assert cur.fetchone() == (1,)

            cur.execute(
                sql.SQL(
                    "SELECT * FROM {} ORDER BY transaction_id;"
                ).format(
                    sql.Identifier(missing_schema, TEST_TABLE)
                )
            )

            result = cur.fetchall()

            assert result == FIRST_DATA

@pytest.mark.parametrize(
    "invalid_rows",
    [
        [
            (
                "T9001", "C901", "Electronics", "Mouse",
                5.0, 1, 5.0, "Cash", "Online",
                pd.Timestamp("2025-01-02"), False
            ),
            (
                "T9001", "C902", "Electronics", "Keyboard",
                10.0, 1, 10.0, "Cash", "Online",
                pd.Timestamp("2025-01-03"), False
            ),
        ],

        [
            (
                None, "C102", "Electronics", "Mouse",
                5.0, 1, 5.0, "Cash", "Online",
                pd.Timestamp("2025-01-02"), False
            )
        ],

        [
            (
                "T1002", None, "Electronics", "Mouse",
                5.0, 1, 5.0, "Cash", "Online",
                pd.Timestamp("2025-01-02"), False
            )
        ],

        [
            (
                "T1003", "C103", "Electronics", "Mouse",
                -2, 1, 1, "Cash", "Online",
                pd.Timestamp("2025-01-03"), False
            )
        ],

        [
            (
                "T1004", "C104", "Electronics", "Mouse",
                10.0, 0, 20.0, "Cash", "Online",
                pd.Timestamp("2025-01-04"), False
            )
        ],

        [
            (
                "T1005", "C105", "Electronics", "Mouse",
                10.0, 1, -1, "Cash", "Online",
                pd.Timestamp("2025-01-05"), False
            )
        ],
    ],
    ids=[
        "duplicate_transaction_id",
        "null_transaction_id",
        "null_customer_id",
        "negative_price",
        "non_positive_quantity",
        "negative_total",
    ]
)
def test_transfer_data_rejects_constraint_violations(
    invalid_rows, ensure_table_not_exist, create_test_database
):

    valid_data = pd.DataFrame(FIRST_DATA, columns=COLUMNS)
    invalid_data = pd.DataFrame(invalid_rows, columns=COLUMNS)

    database.transfer_data(valid_data)

    with pytest.raises(
        SystemExit,
        match="rejected the data because a database constraint was violated"
    ):
        database.transfer_data(invalid_data)


    with database.connect_db(TEST_DATABASE, autocommit=True) as conn:

        with conn.cursor() as cur:

            cur.execute(
                sql.SQL(
                    "SELECT * FROM {} ORDER BY transaction_id;"
                ).format(sql.Identifier(TEST_SCHEMA, TEST_TABLE))
            )

            result = cur.fetchall()

            assert result == FIRST_DATA

def test_generate_summary(create_test_database,ensure_table_not_exist):

    with database.connect_db(TEST_DATABASE,autocommit=True) as conn:

        with conn.cursor() as cur:
            
            cur.execute(sql.SQL("""CREATE TABLE {} (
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
                                discount_applied BOOLEAN);""").format(sql.Identifier(TEST_SCHEMA, TEST_TABLE)))
            
            cur.executemany(sql.SQL("""INSERT INTO {} (
                                        transaction_id,
                                        customer_id,
                                        category,
                                        item,
                                        price_per_unit,
                                        quantity,
                                        total_spent,
                                        payment_method,
                                        location,
                                        transaction_date,
                                        discount_applied
                                    )VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);""")
                                    .format(sql.Identifier(TEST_SCHEMA, TEST_TABLE)),SUMMARY_DATA)
        
        result = database.generate_summary()
        assert result == EXPECTED_SUMMARY

