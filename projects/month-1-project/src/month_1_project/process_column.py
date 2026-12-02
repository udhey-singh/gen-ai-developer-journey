import pandas as pd
import logging
import numpy as np
from month_1_project import logger_config
import textwrap

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = {
    "Transaction ID",
    "Customer ID",
    "Category",
    "Price Per Unit",
    "Quantity",
    "Total Spent",
    "Payment Method",
    "Location",
    "Transaction Date",
    "Item",
}
OPTIONAL_COLUMNS = {
    "Discount Applied",
}


# Column validation


def validate_columns(data: pd.DataFrame) -> list[str]:
    """reports -
    1 - missing optional column.
    2 - extra columns and removes them.
    3 - required columns and stops."""
    actual_columns = set(data.columns)

    missing_required: set[str] = REQUIRED_COLUMNS - actual_columns

    missing_optional: set[str] = OPTIONAL_COLUMNS - actual_columns

    extra_columns: set[str] = actual_columns - REQUIRED_COLUMNS - OPTIONAL_COLUMNS

    if missing_optional:
        logger.warning(
            f"The following optional columns are missing: "
            f"{sorted(missing_optional)}"
        )

    if extra_columns:
        logger.warning(
            f"The following unexpected columns were found "
            f"and will not be processed: {sorted(extra_columns)}"
        )

    if missing_required:
        message = (
            f"The following required columns are missing: "
            f"{sorted(missing_required)}. Processing cannot continue."
        )

        logger.error(message)
        raise SystemExit(message)

    return sorted(extra_columns)


# Helper functions


def _is_boolean_value(value: object) -> bool:
    """return True if the dtype is bool else False"""
    return isinstance(value, (bool, np.bool_))

def get_non_string_mask(given_series: pd.Series) -> pd.Series:
    return given_series.notna() & ~given_series.apply(type).eq(str)

def format_error_rows(values: pd.Series, is_repetitive: bool) -> str:
    """Returns formatted row numbers or row-value pairs."""

    if is_repetitive:
        row_numbers = ", ".join(str(row + 2) for row in values.index)
        return textwrap.fill(row_numbers, width=100)

    lines:list[str] = []
    current_line:list[str] = []
    current_length:int = 0
    separator:str = " | "

    for row, value in values.items():
        pair = f"row {row + 2} : {value}"

        additional_length = (
            len(pair) if not current_line else len(separator) + len(pair)
        )

        if current_line and current_length + additional_length > 100:
            lines.append(separator.join(current_line))
            current_line = [pair]
            current_length = len(pair)
        else:
            current_line.append(pair)
            current_length += additional_length

    if current_line:
        lines.append(separator.join(current_line))

    return "\n".join(lines)


def validate_required_string_column(
    series: pd.Series,
    column_name: str,
) -> pd.Series:
    """Raises error if non - string or missing or blank values are found else removes trailing/leaning whitespaces from each value"""

    non_string_mask = get_non_string_mask(series)

    if non_string_mask.any():
        message = (
            f"The program is stopping because the following rows "
            f"of {column_name} contain non-string values:\n"
            f"{format_error_rows(series[non_string_mask],is_repetitive=False)}"
        )

        logger.error(message)
        raise SystemExit(message)

    missing_values_mask = series.isna()

    if missing_values_mask.any():
        message = (
            f"The program is stopping because the following rows "
            f"of {column_name} are missing:\n"
            f"{format_error_rows(series[missing_values_mask],is_repetitive=True)}"
        )

        logger.error(message)
        raise SystemExit(message)

    converted = series.str.strip()

    blanks_mask = converted.eq("").fillna(False)

    if blanks_mask.any():
        message = (
            f"The program is stopping because the following rows "
            f"of {column_name} contain blank values:\n"
            f"{format_error_rows(series[blanks_mask],is_repetitive=False)}"
        )

        logger.error(message)
        raise SystemExit(message)

    return converted


def report_remaining_missing_values(series: pd.Series) -> None:
    """Find values still missing after processing and reports their count"""

    missing_count = series.isna().sum()

    column_name = series.name

    message = (
        f"Total {column_name} values remaining missing "
        f"after processing: {missing_count}"
    )

    logger.info(message)


def report_values(
    series: pd.Series,
    mask: pd.Series,
    message: str,
    missing: bool,
    level: int = logging.WARNING,
) -> None:
    """logs (row,value) pairs with given message"""
    mask = mask.fillna(False)

    if mask.any():
        logger.log(
            level,
            f"{message}\n\n{format_error_rows(series[mask],missing)}\n",
        )


# Category,payment method and location column process


def process_categorical_column(
    series: pd.Series,
    allowed_values: list[str],
) -> pd.Series:
    """converts all values that are not mentioned in input values, convert them to missing values and logs in log file

    Args:
        series (pd.Series): Series to process
        allowed_values (list[str]): list of values that should exist in the series

    Returns:
        pd.Series: returns pandas series with string nullable dtype
    """

    allowed_lookup = {value.title(): value for value in allowed_values}

    cleaned = series.copy()

    non_string_mask =  get_non_string_mask(series)

    report_values(
        series,
        non_string_mask,
        f"Following rows have non-string {series.name} values that will be converted to missing values:",
        False,
    )

    missing_mask = cleaned.isna()

    report_values(
        series, missing_mask, f"Following rows have missing {series.name} values:", True
    )

    # Cast string dtype to allow pd.NA then safely use str methods 
    cleaned = cleaned.astype("string")
    cleaned.loc[non_string_mask] = pd.NA
    cleaned = cleaned.str.strip().str.title()

    blank_mask = cleaned.eq("").fillna(False)

    report_values(
        series,
        blank_mask,
        f"Following rows have blank {series.name} values that will be converted to missing values:",
        True,
    )

    cleaned.loc[blank_mask] = pd.NA

    non_matching_mask = cleaned.notna() & ~cleaned.isin(
        allowed_lookup.keys()
    )

    report_values(
        series,
        non_matching_mask,
        f"Following rows have unrecognized {series.name} values that will be converted to missing values:",
        False,
    )

    cleaned.loc[non_matching_mask] = pd.NA

    return cleaned.replace(allowed_lookup)

# Transaction_ID process

def validate_transaction_id(series: pd.Series) -> pd.Series:
    """stops program if non - string or duplicate values are found and logs them in log file

    Args:
        series (pd.Series): Series to process

    Raises:
        SystemExit: stops program if non - string or duplicate values are found 

    Returns:
        pd.Series: Series with removed trailing/leading whitespaces.
    """
    
    converted = validate_required_string_column(
        series,
        "Transaction ID",
    )

    # Check for duplicate IDs after stripping whitespace
    duplicate_mask = converted.duplicated(keep=False)

    if duplicate_mask.any():
        message = (
            "The program is stopping because the following rows "
            "contain Transaction IDs that are not unique:\n"
            f"{format_error_rows(series[duplicate_mask],is_repetitive=False)}\n"
            "The Transaction ID column must contain unique values. "
            "Processing cannot continue."
        )

        logger.error(message)
        raise SystemExit(message)

    return converted


# Customer_ID process


def validate_customer_id(series: pd.Series) -> pd.Series:
    """stops program if non - string values are found and logs them in log file

    Args:
        series (pd.Series): Series to process

    Returns:
        pd.Series: Series with removed trailing/leading whitespaces.
    """
    return validate_required_string_column(
        series,
        "Customer ID",
    )


# Item process


def process_item(series: pd.Series) -> pd.Series:
    """converts all non - string values to missing and logs them in log file"""

    cleaned = series.copy()

    missing_items_mask = cleaned.isna()
    report_values(
        cleaned,
        missing_items_mask,
        "Following rows of Item column are missing:",
        True,
    )
    non_string_mask = get_non_string_mask(cleaned)

    report_values(
        cleaned,
        non_string_mask,
        "Following rows have non-string values and are converted to missing values:",
        False,
    )
    cleaned = cleaned.astype("string").str.strip()
    cleaned.loc[non_string_mask] = pd.NA
    blank_rows = cleaned.eq("").fillna(False)

    report_values(
        cleaned,
        blank_rows,
        "Following rows of Item column have blank values and are converted to missing values:",
        True,
    )

    cleaned.loc[blank_rows] = pd.NA

    return cleaned


# Price Per Unit, quantity and total spent process


def process_numeric_column(
    series: pd.Series,
    final_type: str | None,
    allow_zero: bool,
    report_negative_or_zero_value: str,
    remove_fractional_values: bool,
) -> pd.Series:
    """ Keeps only numeric values that follow given criterias rest is converted to missing.

    Args:
        series (pd.Series): series to process.
        final_type (str | None): final dtype of the column.
        allow_zero (bool): True if value zero is allowed for the column else False. 
        report_negative_or_zero_value (str): zero/zero or negative for reporting
        remove_fractional_values (bool): True to remove fractional values else False

    Returns:
        pd.Series: series with dtype according to final_type parameter
    """
    
    missing_mask = series.isna()

    report_values(
        series, missing_mask, f"Following rows of {series.name} are missing:", True
    )

    # Fast check if the entire column has Boolean dtype otherwise to_numeric converts bool to 1/0
    if pd.api.types.is_bool_dtype(series.dtype):
        invalid_mask = series.notna()

        report_values(
            series,
            invalid_mask,
            f"Following rows have Boolean {series.name} values "
            "that will be converted to missing values:",
            False,
        )

        if final_type is None:
            return pd.Series(
                np.nan,
                index=series.index,
                dtype="float64",
                name=series.name,
            )

        return pd.Series(
            pd.NA,
            index=series.index,
            dtype=final_type,
            name=series.name,
        )

    # Only inspect individual types for object-dtype columns.
    numeric_input = series

    if pd.api.types.is_object_dtype(series.dtype):
        unsupported_mask = series.notna() & series.map(_is_boolean_value)
        numeric_input = series.mask(unsupported_mask, other=pd.NA)

    
    numeric_values = pd.to_numeric(
        numeric_input,
        errors="coerce",
    )

    non_numeric_mask = numeric_values.isna() & series.notna()

    report_values(
        series,
        non_numeric_mask,
        f"Following rows have non-numeric or unsupported {series.name} values that will be converted to missing values:",
        False,
    )

    infinite_mask = numeric_values.isin([np.inf, -np.inf])

    report_values(
        series,
        infinite_mask,
        f"Following rows have infinite {series.name} values "
        "that will be converted to missing values:",
        True,
    )

    if allow_zero:
        invalid_mask = numeric_values.lt(0)
    else:
        invalid_mask = numeric_values.le(0)

    invalid_mask = invalid_mask.fillna(False) & ~infinite_mask
    report_values(
        series,
        invalid_mask,
        f"Following rows have {report_negative_or_zero_value} {series.name} values "
        "that will be converted to missing values:",
        False,
    )
    invalid_values_mask = non_numeric_mask | infinite_mask | invalid_mask

    if remove_fractional_values:
        fractional_mask = (
            numeric_values.notna()
            & numeric_values.gt(0)
            & numeric_values.mod(1).ne(0)
            & ~infinite_mask
        ).fillna(False)
        invalid_values_mask = invalid_values_mask | fractional_mask
        report_values(
            series,
            fractional_mask,
            f"Following rows have fractional {series.name} values "
            "that will be converted to missing values:",
            False,
        )

    # Replace invalid values before converting to the final dtype.
    numeric_values = numeric_values.mask(invalid_values_mask, pd.NA)

    if final_type is not None:
        numeric_values = numeric_values.astype(final_type)

    return numeric_values


# Transaction Date validation


def process_transaction_date(series: pd.Series) -> pd.Series:
    """Converts non - datetime and values that do not follow the format to missing values and logs them in log file. 

    Args:
        series (pd.Series): Series to process.

    Returns:
        pd.Series: Series with datetime64[s] dtype
    """
    date_formats = [
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%Y.%m.%d",
        "%Y %b %d",
        "%Y %B %d",
        "%y %b %d",
        "%y %B %d",
        "%y-%m-%d",
        "%y/%m/%d",
    ]

    converted_to_transaction_date = pd.Series(
        pd.NaT,
        index=series.index,
        dtype="datetime64[s]",
        name=series.name,
    )
    
    if pd.api.types.is_string_dtype(series) or pd.api.types.is_object_dtype(series):
        converted = series.str.strip()
    else:
        converted = series
    blank_mask = converted.eq("").fillna(False)
    if blank_mask.any():
        report_values(
            series,
            blank_mask,
            "Following rows have blank Transaction Date and are converted to missing values",
            True,
        )

    # Try each format in order against only the rows still unparsed
    for date_format in date_formats:

        unparsed_mask = converted.notna() & converted_to_transaction_date.isna()

        if not unparsed_mask.any():
            break

        parsed_dates = pd.to_datetime(
            converted.loc[unparsed_mask],
            format=date_format,
            errors="coerce",
        )

        successful_dates = parsed_dates.astype("datetime64[s]").dropna()

        converted_to_transaction_date.loc[successful_dates.index] = successful_dates

    invalid_dates_mask = converted_to_transaction_date.isna() & series.notna()

    report_values(
        series,
        invalid_dates_mask,
        "Following rows contain Transaction Date values that could not be parsed using the supported formats:",
        False,
    )

    missing_mask = series.isna()

    report_values(
        series,
        missing_mask,
        "Following rows have missing Transaction Date values:",
        True,
    )
    return converted_to_transaction_date


# Discount applied validation


def process_discount_applied(series: pd.Series) -> pd.Series:
    """Keeps values that follow the specified format and rest are converted to missing values"""
    allowed_values = {
        "true": True,
        "false": False,
        "t": True,
        "f": False,
        "yes": True,
        "no": False,
        "y": True,
        "n": False,
    }
    
    converted = series.astype("string").str.strip().str.lower()

    blank_mask = series.notna() & converted.eq("").fillna(False)

    report_values(
        series,
        blank_mask,
        "Following rows have blank Discount Applied values that will be converted to missing values:",
        True,
    )
    converted.loc[blank_mask] = pd.NA

    missing_mask = series.isna()

    report_values(
        series,
        missing_mask,
        "Following rows have missing Discount Applied values:",
        True,
    )

    invalid_mask = series.notna() & ~converted.isin(allowed_values)
    report_values(
        series,
        invalid_mask,
        "Following rows have invalid Discount Applied values that will be converted to missing values:",
        False,
    )

    converted = converted.map(allowed_values, na_action="ignore").astype("boolean")

    return converted

