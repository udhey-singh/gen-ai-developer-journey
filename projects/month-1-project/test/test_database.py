import pytest
from month_1_project import database
import psycopg
import pandas as pd
from datetime import date
from decimal import Decimal


def test_check_ownership_rejects_invalid_table(mocker):

    fake_connection = mocker.MagicMock()
    fake_cursor = fake_connection.cursor.return_value.__enter__.return_value
    fake_cursor.fetchone.return_value = (False, database.APP_MARKER, "r")

    with pytest.raises(SystemExit):
        database.check_ownership(fake_connection)
    fake_cursor.execute.assert_called_once()

    assert fake_cursor.execute.call_args.args[1] == (
    database.SCHEMA,
    database.TABLE
)


@pytest.fixture
def fake_connect(mocker):
    return mocker.patch.object(database.psycopg,"connect")

@pytest.mark.parametrize("autocommit_value",[True,False])
def test_connect_db_connection_success(fake_connect,autocommit_value):

    mock_connect = fake_connect.return_value
    result = database.connect_db("db", autocommit=autocommit_value)

    assert mock_connect is result

    fake_connect.assert_called_once_with(
        dbname="db",
        host=database.HOST,
        user=database.USER,
        password=database.PASSWORD,
        port=database.PORT,
        autocommit=autocommit_value,
        connect_timeout=3,
    )

def test_connect_db_error(fake_connect):

    fake_connect.side_effect = psycopg.OperationalError

    with pytest.raises(
        SystemExit,
        match="Unable to connect to PostgreSQL",
    ):
        database.connect_db("test", autocommit=False)
    

@pytest.fixture
def fake_connect_db(mocker):
    return mocker.patch.object(database,"connect_db")

def test_ensure_database_exist_operational_error(fake_connect_db):

    mock_connect = fake_connect_db.return_value.__enter__.return_value

    fake_cursor = mock_connect.cursor.return_value.__enter__.return_value

    fake_cursor.execute.side_effect = psycopg.OperationalError(
        "Connection-related database error"
    )

    with pytest.raises(
        SystemExit,
        match="An operational error occurred while working with the database",
    ):

        database.ensure_database_exists()


def test_ensure_database_exist_privilege_error(fake_connect_db):

    mock_connect = fake_connect_db.return_value.__enter__.return_value

    fake_cursor = mock_connect.cursor.return_value.__enter__.return_value

    fake_cursor.fetchone.return_value = None

    fake_cursor.execute.side_effect = [
        None,
        psycopg.errors.InsufficientPrivilege("Insufficient privileges"),
    ]

    with pytest.raises(
        SystemExit,
        match="does not have permission to create a database",
    ):
        database.ensure_database_exists()

@pytest.mark.parametrize(
    "error,message",
    [
        (psycopg.errors.DuplicateTable, "cannot create a table"),
        (psycopg.errors.InsufficientPrivilege, "lacks the privileges"),
        (psycopg.OperationalError, "operational error"),
    ],
    ids=["duplicate_table", "insufficient_privilege", "operational_error"]
)
def test_transfer_data_errors(error, message, mocker):

    mock_ensure_database = mocker.patch.object(
        database, "ensure_database_exists"
    )

    mock_connect_db = mocker.patch.object(database, "connect_db")

    fake_connect = mock_connect_db.return_value.__enter__.return_value

    mock_check_ownership = mocker.patch.object(
        database, "check_ownership"
    )
    mock_check_ownership.return_value = True

    fake_cursor = fake_connect.cursor.return_value.__enter__.return_value

    if error is psycopg.errors.DuplicateTable:
        fake_cursor.execute.side_effect = [
            None,
            error("table already exists")
        ]
    else:
        fake_cursor.execute.side_effect = error("database operation failed")

    with pytest.raises(SystemExit, match=message):
        database.transfer_data(pd.DataFrame())

    mock_ensure_database.assert_called_once()

    mock_connect_db.assert_called_once_with(
        database.DATABASE,
        autocommit=False
    )

def test_generate_summary_error(mocker):
    fake_connect = mocker.patch.object(database,
        "connect_db"
    ).return_value.__enter__.return_value

    fake_cursor = fake_connect.cursor.return_value.__enter__.return_value

    fake_cursor.execute.side_effect = psycopg.OperationalError("Connection-related database error")

    with pytest.raises(SystemExit,match="operational error"):
        database.generate_summary()

def test_table_format_empty_summary(capsys):

    database.table_format(
        summary={"frequency_of_each_payment_method": []},
        message="FREQUENCY OF EACH PAYMENT METHOD",
        column=["Payment Method", "Frequency"],
        summary_key="frequency_of_each_payment_method",
        formats={"Frequency": lambda x: f"{x:,}"},
    )

    result = capsys.readouterr()

    assert result.out == "\nFREQUENCY OF EACH PAYMENT METHOD\nNo valid data available.\n"

def test_display_summary(capsys):

    summary = {
        "overall": [
            (1250, Decimal("24500.75"), 120, 310, 124)
        ],

        "top_3_customers_with_most_purchases": [
            (118, "C101", 1245),
            (118, "C205", 38),
            (118, "C300", 31),
        ],

        "frequency_of_each_payment_method": [
            (120, "Cash", 1055),
            (120, "Credit Card", 40),
            (120, "UPI", 25),
        ],

        "days_with_most_sales": [
            (115, date(2025, 1, 5), Decimal("1850.50")),
            (115, date(2025, 1, 8), Decimal("720.00")),
            (115, date(2025, 1, 12), Decimal("640.25")),
        ],

        "most_sold_items_per_category": [
            (110, "Clothing", "Jeans", 1320),
            (110, "Electronics", "Headphones", 45),
            (110, "Food", "Coffee", 25),
        ],
    }

    database.display_summary(summary)

    result = capsys.readouterr().out

    expected_overall = (
        "Total number of transactions: 1,250\n"
        "\nTotal sales revenue: 24,500.75\n"
        "Based on 120 valid rows out of 1,250 transactions.\n"
        "\nTotal number of products sold: 310\n"
        "Based on 124 valid rows out of 1,250 transactions."
    )

    assert expected_overall in result

    assert all(
        value in result
        for value in [
            "TOP 3 CUSTOMERS BY PRODUCTS PURCHASED",
            "Customer ID",
            "FREQUENCY OF EACH PAYMENT METHOD",
            "Payment Method",
            "TOP 3 DATES BY REVENUE",
            "Date",
            "MOST-SOLD ITEM(S) PER CATEGORY",
            "Category",
            "Item",
        ]
    )

    assert all(
        value in result
        for value in [
            "Valid rows: 118",
            "1,245",
            "Valid rows: 120",
            "1,055",
            "Valid rows: 115",
            "1,850.50",
            "Valid rows: 110",
            "1,320",
        ]
    )
    
def test_display_summary_handles_none_overall(capsys):

    summary = {
        "overall": [(10, None, 0, None, 0)],
        "top_3_customers_with_most_purchases": [],
        "frequency_of_each_payment_method": [],
        "days_with_most_sales": [],
        "most_sold_items_per_category": [],
    }

    database.display_summary(summary)

    result = capsys.readouterr().out

    expected_overall = (
        "Total number of transactions: 10\n"
        "\nTotal sales revenue: No valid data available.\n"
        "Based on 0 valid rows out of 10 transactions.\n"
        "\nTotal number of products sold: No valid data available.\n"
        "Based on 0 valid rows out of 10 transactions."
    )

    assert expected_overall in result
    assert result.count("No valid data available.") == 6


def test_display_summary_formats_zero_revenue(capsys):

    summary = {
        "overall": [(5, Decimal("0"), 5, 10, 5)],
        "top_3_customers_with_most_purchases": [],
        "frequency_of_each_payment_method": [],
        "days_with_most_sales": [],
        "most_sold_items_per_category": [],
    }

    database.display_summary(summary)

    result = capsys.readouterr().out

    assert "Total sales revenue: 0.00" in result
    assert "Total number of products sold: 10" in result