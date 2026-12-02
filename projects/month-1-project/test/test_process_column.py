import pytest
from month_1_project import process_column
import pandas as pd
import numpy as np
import logging

# Test for Transaction ID and Customer ID

transaction_customer_id = pytest.mark.parametrize(
    "validate_column",
    (process_column.validate_transaction_id, process_column.validate_customer_id),
    ids=[
        "Transaction ID",
        "Customer ID",
    ],
)


@transaction_customer_id
@pytest.mark.parametrize(
    "non_string_values",
    [
        pd.Series([10]),
        pd.Series([10.2]),
        pd.Series([True]),
        pd.Series([pd.Timestamp(2026, 1, 1)]),
    ],
    ids=["integer", "float", "boolean", "datetime"],
)
def test_non_string_values(validate_column, non_string_values, caplog):

    with pytest.raises(SystemExit, match="non-string values"):
        validate_column(non_string_values)
    text = caplog.text
    assert "non-string values" in text
    assert "ERROR" in text
    assert "row 2" in text


@transaction_customer_id
@pytest.mark.parametrize(
    "missing_values", [pd.Series([np.nan]), pd.Series([None]), pd.Series([pd.NA])],
    ids=["nan", "None", "NA"]
)
def test_missing_values(validate_column, missing_values, caplog):
    
    with pytest.raises(SystemExit, match="missing"):
        validate_column(missing_values)
    text = caplog.text
    assert "are missing" in text
    assert "ERROR" in text
    assert "2" in text


@transaction_customer_id
@pytest.mark.parametrize("blanks", ["", "  "])
def test_blank_values(validate_column, blanks, caplog):

    with pytest.raises(SystemExit, match="blank values"):
        validate_column(pd.Series([blanks]))
    text = caplog.text
    assert "blank values" in text
    assert "ERROR" in text
    assert "row 2" in text


@transaction_customer_id
def test_string_values(validate_column, caplog):

    pd.testing.assert_series_equal(
        pd.Series(["Hello"]), validate_column(pd.Series(["  Hello "]))
    )
    assert caplog.text == ""


def test_duplicate_transaction_id_validate(caplog):

    with pytest.raises(SystemExit, match="not unique"):
        process_column.validate_transaction_id(pd.Series(["hello", " hello"]))
    text = caplog.text
    assert "are not unique" in text
    assert "ERROR" in text
    assert "row 2" in text and "row 3" in text


def test_customer_id_duplicates(caplog):
    
    # no error should be raised as duplicates are allowed
    pd.testing.assert_series_equal(
        pd.Series(["Hello", "Hello"]),
        process_column.validate_customer_id(pd.Series(["Hello", "Hello"])),
    )
    assert caplog.text == ""


# Test for Category,payment method and location

categorical_columns = pytest.mark.parametrize(
    "column_name,allowed_values",
    [
        ("Payment Method", ["Cash", "Credit Card", "Digital Wallet"]),
        ("Location", ["In-Store", "Online"]),
        (
            "Category",
            [
                "Electric household essentials",
                "Furniture",
                "Food",
                "Milk Products",
                "Butchers",
                "Beverages",
                "Computers and electric accessories",
                "Patisserie",
            ],
        ),
    ],
    ids=["Payment Method", "Location", "Category"],
)


@categorical_columns
@pytest.mark.parametrize(
    "non_string_values",
    [
        pd.Series([10]),
        pd.Series([10.2]),
        pd.Series([True]),
        pd.Series([pd.Timestamp(2026, 1, 1)]),
    ],
    ids=["integer", "float", "boolean", "datetime"],
)
def test_categorical_non_string_values(
    column_name, allowed_values, non_string_values, caplog
):
    non_string_values.name = column_name
    pd.testing.assert_series_equal(
        pd.Series([pd.NA], dtype="string", name=column_name),
        process_column.process_categorical_column(non_string_values, allowed_values),
    )
    text = caplog.text
    assert f"non-string {column_name} values" in text
    assert "WARNING" in text
    assert "row 2" in text


@categorical_columns
@pytest.mark.parametrize(
    "missing_values", [pd.Series([np.nan]), pd.Series([None]), pd.Series([pd.NA])],
    ids=["nan", "None", "NA"]
)
def test_categorical_missing_value(column_name, allowed_values, missing_values, caplog):
    missing_values.name = column_name
    pd.testing.assert_series_equal(
        pd.Series([pd.NA], dtype="string", name=column_name),
        process_column.process_categorical_column(missing_values, allowed_values),
    )
    text = caplog.text
    assert f"missing {column_name} values" in text
    assert "WARNING" in text
    assert "2" in text


@categorical_columns
@pytest.mark.parametrize("blanks", ["", "  "])
def test_categorical_blank_values(column_name, allowed_values, blanks, caplog):
    pd.testing.assert_series_equal(
        pd.Series([pd.NA], dtype="string", name=column_name),
        process_column.process_categorical_column(
            pd.Series([blanks], name=column_name), allowed_values
        ),
    )
    text = caplog.text
    assert f"blank {column_name} values" in text
    assert f"unrecognized {column_name} values" not in text
    assert "WARNING" in text
    assert "2" in text


@categorical_columns
def test_categorical_non_matching_values(column_name, allowed_values, caplog):

    pd.testing.assert_series_equal(
        pd.Series([pd.NA], dtype="string", name=column_name),
        process_column.process_categorical_column(
            pd.Series(["wrong"], name=column_name), allowed_values
        ),
    )
    text = caplog.text
    assert f"unrecognized {column_name} values" in text
    assert "WARNING" in text
    assert "2" in text


@categorical_columns
def test_categorical_normalization_values(column_name, allowed_values, caplog):
    messy_input = f"  {allowed_values[0].lower()}  "
    pd.testing.assert_series_equal(
        pd.Series([allowed_values[0]], dtype="string", name=column_name),
        process_column.process_categorical_column(
            pd.Series([messy_input], name=column_name), allowed_values
        ),
    )
    assert caplog.text == ""


# Test for Item column


@pytest.mark.parametrize(
    "missing_values", [pd.Series([np.nan]), pd.Series([None]), pd.Series([pd.NA])],
    ids=["nan", "None", "NA"]
)
def test_item_missing_value(missing_values, caplog):
    pd.testing.assert_series_equal(
        pd.Series([pd.NA], dtype="string"), process_column.process_item(missing_values)
    )
    text = caplog.text
    assert "missing" in text
    assert "WARNING" in text
    assert "2" in text


@pytest.mark.parametrize(
    "non_string_values",
    [
        pd.Series([10]),
        pd.Series([10.2]),
        pd.Series([True]),
        pd.Series([pd.Timestamp(2026, 1, 1)]),
    ],
    ids=["integer", "float", "boolean", "datetime"],
)
def test_non_string_item(non_string_values, caplog):

    pd.testing.assert_series_equal(
        pd.Series([pd.NA], dtype="string"),
        process_column.process_item(non_string_values),
    )
    text = caplog.text
    assert "non-string values" in text
    assert "WARNING" in text
    assert "row 2" in text


@pytest.mark.parametrize("blanks", ["", "  "])
def test_blank_item_values(blanks, caplog):
    pd.testing.assert_series_equal(
        pd.Series([pd.NA], dtype="string"),
        process_column.process_item(pd.Series([blanks])),
    )
    text = caplog.text
    assert "blank values" in text
    assert "WARNING" in text
    assert "2" in text


def test_valid_item(caplog):
    pd.testing.assert_series_equal(
        pd.Series(["hEllo"], dtype="string"),
        process_column.process_item(pd.Series([" hEllo "])),
    )
    assert "" == caplog.text



# Test for Price Per Unit, Quantity and Total Spent 


numeric_columns = pytest.mark.parametrize(
    "col_name, final_type, allow_zero, report_negative_or_zero_value, remove_fractional_values, expected_value",
    [
        ("Price Per Unit", None, True, "negative", False,np.nan),
        ("Quantity", "Int64", False, "zero or negative", True,pd.NA),
        ("Total Spent", None, True, "negative", False,np.nan),
    ],
    ids=["Price Per Unit", "Quantity", "Total Spent"],
)


@numeric_columns
@pytest.mark.parametrize(
    "missing_values", [pd.Series([np.nan]), pd.Series([None]), pd.Series([pd.NA])],
    ids=["nan", "None", "NA"]
)
def test_missing_numeric_value(
    col_name,
    final_type,
    allow_zero,
    report_negative_or_zero_value,
    remove_fractional_values,
    expected_value,
    missing_values,
    caplog,
):

    missing_values = missing_values.rename(col_name)
    pd.testing.assert_series_equal(
        pd.Series([expected_value], dtype=final_type, name=col_name),
        process_column.process_numeric_column(
            series=missing_values,
            final_type=final_type,
            allow_zero=allow_zero,
            report_negative_or_zero_value=report_negative_or_zero_value,
            remove_fractional_values=remove_fractional_values,
        ),
    )
    text = caplog.text
    assert f"{col_name} are missing" in text
    assert "WARNING" in text
    assert "2" in text


@numeric_columns
def test_bool_datetime_numeric_values(
    col_name,
    final_type,
    allow_zero,
    expected_value,
    report_negative_or_zero_value,
    remove_fractional_values,
    caplog,
):

    pd.testing.assert_series_equal(
        pd.Series([expected_value], dtype=final_type, name=col_name),
        process_column.process_numeric_column(
            series=pd.Series([True], name=col_name),
            final_type=final_type,
            allow_zero=allow_zero,
            report_negative_or_zero_value=report_negative_or_zero_value,
            remove_fractional_values=remove_fractional_values,
        ),
    )
    text = caplog.text
    assert f"Boolean {col_name} values" in text
    assert "WARNING" in text
    assert "row 2" in text


@numeric_columns
def test_object_non_numeric_values(
    col_name, final_type, allow_zero, report_negative_or_zero_value,expected_value, remove_fractional_values, caplog
):

    pd.testing.assert_series_equal(
        pd.Series(
            [
                expected_value,
                expected_value,
                expected_value,
            ],
            dtype=final_type,
            name=col_name,
        ),
        process_column.process_numeric_column(
            series=pd.Series([True, "abc", "true"], name=col_name),
            final_type=final_type,
            allow_zero=allow_zero,
            report_negative_or_zero_value=report_negative_or_zero_value,
            remove_fractional_values=remove_fractional_values,
        ),
    )
    text = caplog.text
    assert f"non-numeric or unsupported {col_name} values" in text
    assert "WARNING" in text
    assert "row 2" in text and "row 3" in text and "row 4" in text


@numeric_columns
@pytest.mark.parametrize("inf_values", [pd.Series([np.inf]), pd.Series([-np.inf])])
def test_inf_numeric_values(
    col_name, final_type, allow_zero, report_negative_or_zero_value,expected_value, remove_fractional_values, inf_values, caplog
):

    inf_values.name = col_name

    pd.testing.assert_series_equal(
        pd.Series([expected_value], dtype=final_type, name=col_name),
        process_column.process_numeric_column(
            series=inf_values,
            final_type=final_type,
            allow_zero=allow_zero,
            report_negative_or_zero_value=report_negative_or_zero_value,
            remove_fractional_values=remove_fractional_values,
        ),
    )

    text = caplog.text
    assert f"infinite {col_name} values" in text
    assert f"{report_negative_or_zero_value} {col_name} values" not in text
    assert f"fractional {col_name} values" not in text
    assert "WARNING" in text
    assert "2" in text


@numeric_columns
def test_negative_numeric_values(
    col_name, final_type, allow_zero, report_negative_or_zero_value,expected_value, remove_fractional_values, caplog
):

    pd.testing.assert_series_equal(
        pd.Series([expected_value, expected_value], dtype=final_type, name=col_name),
        process_column.process_numeric_column(
            series=pd.Series([-1, -1.5], name=col_name),
            final_type=final_type,
            allow_zero=allow_zero,
            report_negative_or_zero_value=report_negative_or_zero_value,
            remove_fractional_values=remove_fractional_values,
        ),
    )
    text = caplog.text
    assert f"{report_negative_or_zero_value} {col_name} values" in text
    assert f"fractional {col_name} values" not in text
    assert "WARNING" in text
    assert "row 2" in text


def test_invalid_zero_quantity_value(caplog):
    pd.testing.assert_series_equal(
        pd.Series([pd.NA], dtype="Int64", name="Quantity"),
        process_column.process_numeric_column(
            series=pd.Series([0], name="Quantity"),
            final_type="Int64",
            allow_zero=False,
            report_negative_or_zero_value="zero or negative",
            remove_fractional_values=True,
        ),
    )
    text = caplog.text
    assert "zero or negative Quantity values" in text
    assert "WARNING" in text
    assert "row 2" in text


def test_invalid_fractional_quantity_values(caplog):
    pd.testing.assert_series_equal(
        pd.Series([pd.NA, pd.NA], dtype="Int64", name="Quantity"),
        process_column.process_numeric_column(
            series=pd.Series([1.5, "1.6"], name="Quantity"),
            final_type="Int64",
            allow_zero=False,
            report_negative_or_zero_value="zero or negative",
            remove_fractional_values=True,
        ),
    )
    text = caplog.text
    assert "fractional Quantity values" in text
    assert "WARNING" in text
    assert "row 2" in text and "row 3" in text


@numeric_columns
def test_valid_numeric_values(
    col_name, final_type, allow_zero, report_negative_or_zero_value,
    remove_fractional_values, expected_value, caplog
):
    pd.testing.assert_series_equal(
        pd.Series([1, 1, 2, 2], dtype=final_type, name=col_name),
        process_column.process_numeric_column(
            series=pd.Series([1, "1", 2.0, "2.0"], name=col_name),
            final_type=final_type,
            allow_zero=allow_zero,
            report_negative_or_zero_value=report_negative_or_zero_value,
            remove_fractional_values=remove_fractional_values,   
        ),
        check_dtype=final_type is not None
    )
    assert caplog.text == ""


@pytest.mark.parametrize("col_name", ["Price Per Unit", "Total Spent"])
def test_valid_zero_and_fractional_values(col_name, caplog):
    pd.testing.assert_series_equal(
        pd.Series([0, 1.5, 1.6], dtype=None, name=col_name),
        process_column.process_numeric_column(
            series=pd.Series([0, 1.5, "1.6"], name=col_name),
            final_type=None,
            allow_zero=True,
            report_negative_or_zero_value="negative",
            remove_fractional_values=False,
        ),
    )
    assert caplog.text == ""


# Test for Transaction date 


@pytest.mark.parametrize(
    "missing_values", [pd.Series([np.nan]), pd.Series([None]), pd.Series([pd.NA])]
)
def test_missing_transaction_values(missing_values, caplog):

    pd.testing.assert_series_equal(
        pd.Series([pd.NaT], dtype="datetime64[s]"),
        process_column.process_transaction_date(missing_values),
    )

    text = caplog.text
    assert "missing Transaction Date values" in text
    assert "WARNING" in text
    assert "2" in text


@pytest.mark.parametrize("blanks", ["", "  "])
def test_blank_transaction_values(blanks,caplog):

    pd.testing.assert_series_equal(pd.Series([pd.NaT],dtype="datetime64[s]"),
    process_column.process_transaction_date(pd.Series([blanks])))
    
    text = caplog.text
    assert "blank Transaction Date" in text
    assert "WARNING" in text
    assert "row 2" in text


@pytest.mark.parametrize(
    "invalid_values",
    [
        pd.Series([10]),
        pd.Series([10.5]),
        pd.Series([True]),
        pd.Series(["10"]),
        pd.Series(["10/11/2006"]),
        pd.Series(["2026-02-30"]),
    ],
    ids=[
        "int",
        "float",
        "bool",
        "non_date_str",
        "unsupported_format_dd_mm_yyyy",
        "impossible_calendar_date",
    ],
)
def test_invalid_transaction_values(invalid_values, caplog):
    pd.testing.assert_series_equal(
        pd.Series([pd.NaT], dtype="datetime64[s]"),
        process_column.process_transaction_date(invalid_values),
    )

    text = caplog.text
    assert (
        "rows contain Transaction Date values that could not be parsed using the supported formats"
        in text
    )
    assert "missing Transaction Date values" not in text
    assert "WARNING" in text
    assert "row 2" in text

@pytest.mark.parametrize(
    "valid_dates",
    [
        pd.Series(["2006-11-09"]),
        pd.Series(["2006/11/09"]),
        pd.Series(["2006.11.09"]),
        pd.Series(["2006 Nov 09"]),
        pd.Series(["2006 November 09"]),
        pd.Series(["06 Nov 09"]),
        pd.Series(["06 November 09"]),
        pd.Series(["06-11-09"]),
        pd.Series(["06/11/09"]),
        pd.Series(["  2006-11-09  "]),
    ],
    ids=[
        "YYYY-MM-DD",
        "YYYY/MM/DD",
        "YYYY.MM.DD",
        "YYYY_Mon_DD",
        "YYYY_Month_DD",
        "YY_Mon_DD",
        "YY_Month_DD",
        "YY-MM-DD",
        "YY/MM/DD",
        "whitespace_padded",
    ],
)
def test_valid_transaction_values(valid_dates, caplog):
    pd.testing.assert_series_equal(
        pd.Series(["2006-11-09"], dtype="datetime64[s]"),
        process_column.process_transaction_date(valid_dates),
    )

    assert caplog.text == ""


# Test for discount applied 


@pytest.mark.parametrize(
    "missing_values", [pd.Series([np.nan]), pd.Series([None]), pd.Series([pd.NA])],
    ids=["nan", "None", "NA"]
)
def test_missing_discount_values(missing_values,caplog):
    
    pd.testing.assert_series_equal(pd.Series([pd.NA],dtype="boolean"),
    process_column.process_discount_applied(missing_values))
    
    text = caplog.text
    assert "missing Discount Applied values" in text
    assert "blank Discount Applied values" not in text
    assert "unrecognized Discount Applied values" not in text
    assert "WARNING" in text
    assert "2" in text

@pytest.mark.parametrize(
    "blanks",
    [pd.Series([""]), pd.Series(["  "])],
    ids=["empty_str", "whitespace_str"],
)
def test_blank_discount_values(blanks, caplog):
    pd.testing.assert_series_equal(
        pd.Series([pd.NA], dtype="boolean"),
        process_column.process_discount_applied(blanks),
    )

    text = caplog.text
    assert "blank Discount Applied values" in text
    assert "unrecognized Discount Applied values" not in text
    assert "missing Discount Applied values" not in text
    assert "WARNING" in text
    assert "row 2" in text

@pytest.mark.parametrize(
    "invalid_values",
    ["hello ", 10, 1.0],
    ids=["str", "int", "float"],
)
def test_invalid_discount_values(invalid_values, caplog):
    pd.testing.assert_series_equal(
        pd.Series([pd.NA], dtype="boolean"), 
        process_column.process_discount_applied(pd.Series([invalid_values])),
    )

    text = caplog.text
    assert "invalid Discount Applied values" in text
    assert "blank Discount Applied values" not in text
    assert "missing Discount Applied values" not in text
    assert "WARNING" in text
    assert "row 2" in text

def test_valid_discount_values(caplog):

    pd.testing.assert_series_equal(pd.Series([True,True,True,False,False,False],dtype="boolean"),
    process_column.process_discount_applied(pd.Series(["True","yes","y","False","no","n"])))
    
    assert caplog.text == ""


# Test for Helper functions


def test_validate_columns_all_columns_present(caplog):
    columns = (
        process_column.REQUIRED_COLUMNS
        | process_column.OPTIONAL_COLUMNS
    )
    data = pd.DataFrame(columns=sorted(columns))

    result = process_column.validate_columns(data)

    assert result == []
    assert caplog.text == ""

def test_validate_two_missing_optional_and_extra_columns(caplog):
    extra_columns = {
        "__unexpected_test_column_a__",
        "__unexpected_test_column_b__",
    }

    data = pd.DataFrame(
        columns=sorted(process_column.REQUIRED_COLUMNS | extra_columns)
    )

    result = process_column.validate_columns(data)

    assert result == sorted(extra_columns)

    warning_messages = [
        record.getMessage()
        for record in caplog.records
        if record.levelno == logging.WARNING
    ]

    assert any(
        "optional columns are missing" in message
        and str(sorted(process_column.OPTIONAL_COLUMNS)) in message
        for message in warning_messages
    )

    assert any(
        "unexpected columns were found" in message
        and str(sorted(extra_columns)) in message
        for message in warning_messages
    )

def test_validate_one_missing_optional_and_extra_columns(caplog):
    extra_column = "__unexpected_test_column__"
    expected_columns = (
        process_column.REQUIRED_COLUMNS
        | process_column.OPTIONAL_COLUMNS
    )

    while extra_column in expected_columns:
        extra_column += "_"

    data = pd.DataFrame(
        columns=sorted(process_column.REQUIRED_COLUMNS | {extra_column})
    )

    result = process_column.validate_columns(data)

    assert result == [extra_column]

    warning_messages = [
        record.getMessage()
        for record in caplog.records
        if record.levelno == logging.WARNING
    ]

    assert any(
        "optional columns are missing" in message
        and str(sorted(process_column.OPTIONAL_COLUMNS)) in message
        for message in warning_messages
    )

    assert any(
        "unexpected columns were found" in message
        and extra_column in message
        for message in warning_messages
    )

def test_validate_columns_missing_required_column(caplog):
    missing_column = sorted(process_column.REQUIRED_COLUMNS)[0]

    columns = (
        (process_column.REQUIRED_COLUMNS - {missing_column})
        | process_column.OPTIONAL_COLUMNS
    )

    data = pd.DataFrame(columns=sorted(columns))

    with pytest.raises(SystemExit) as exc_info:
        process_column.validate_columns(data)

    expected_message = (
        f"The following required columns are missing: "
        f"{[missing_column]}. Processing cannot continue."
    )

    assert exc_info.value.code == expected_message

    error_messages = [
        record.getMessage()
        for record in caplog.records
        if record.levelno == logging.ERROR
    ]

    assert any(expected_message == message for message in error_messages)

@pytest.mark.parametrize(
    ("values", "expected_count"),
    [
        ([10, 20, 30], 0),
        ([10, None, 30, None], 2),
    ],
)
def test_report_remaining_missing_values(caplog, values, expected_count):
    series = pd.Series(values, name="Quantity")

    caplog.set_level(logging.INFO)

    process_column.report_remaining_missing_values(series)

    expected_message = (
        f"Total Quantity values remaining missing "
        f"after processing: {expected_count}"
    )

    assert len(caplog.records) == 1
    assert caplog.records[0].levelno == logging.INFO
    assert caplog.records[0].getMessage() == expected_message

def test_format_error_rows_wraps_long_lines():
    values = pd.Series(["a" * 44, "b" * 44])
    expected = f"row 2 : {'a' * 44}\nrow 3 : {'b' * 44}"

    assert (
        process_column.format_error_rows(values, is_repetitive=False)
        == expected
    )


def test_format_error_rows_with_empty_series():
    values = pd.Series(dtype="object")

    assert process_column.format_error_rows(values, is_repetitive=False) == ""