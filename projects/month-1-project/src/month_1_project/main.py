import pandas as pd
from month_1_project import process_column, cli,database


def main() -> None:

    args = cli.get_inputs()

    data: pd.DataFrame = pd.read_csv(args.csv_file)

    if data.empty:
        raise SystemExit(
            "The CSV file is empty and contains no data to process, the program is stopping"
        )

    canonical_columns = {
        name.casefold(): name
        for name in (process_column.REQUIRED_COLUMNS | process_column.OPTIONAL_COLUMNS)
    }

    data.columns = [
        canonical_columns.get(
            str(column).strip().casefold(),
            str(column).strip(),
        )
        for column in data.columns
    ]

    extra_columns = process_column.validate_columns(data)

    if extra_columns:
        data = data.drop(columns=extra_columns)

    
    data["Transaction ID"] = process_column.validate_transaction_id(data["Transaction ID"])

    
    data["Customer ID"] = process_column.validate_customer_id(data["Customer ID"])

     
    data["Category"] = process_column.process_categorical_column(
        data["Category"],
        args.categories,
    )

    process_column.report_remaining_missing_values(data["Category"])
    

    data["Item"] = process_column.process_item(data["Item"])

    process_column.report_remaining_missing_values(data["Item"])


    data["Price Per Unit"] = process_column.process_numeric_column(
    data["Price Per Unit"],
    final_type=None,
    allow_zero=True,
    report_negative_or_zero_value="negative",
    remove_fractional_values=False,
)
    process_column.report_remaining_missing_values(data["Price Per Unit"])


    data["Quantity"] = process_column.process_numeric_column(
    data["Quantity"],
    final_type="Int64",
    allow_zero=False,
    report_negative_or_zero_value="zero or negative",
    remove_fractional_values=True,
)
    process_column.report_remaining_missing_values(data["Quantity"])

    
    data["Total Spent"] = process_column.process_numeric_column(
    data["Total Spent"],
    final_type=None,
    allow_zero=True,
    report_negative_or_zero_value="negative",
    remove_fractional_values=False,
)   
    process_column.report_remaining_missing_values(data["Total Spent"])


    data["Payment Method"] = process_column.process_categorical_column(
        data["Payment Method"],
        args.payment_methods,
    )

    process_column.report_remaining_missing_values(data["Payment Method"])


    data["Location"] = process_column.process_categorical_column(data["Location"], args.locations)

    process_column.report_remaining_missing_values(data["Location"])
     

    data["Transaction Date"] = process_column.process_transaction_date(
        data["Transaction Date"]
    )

    process_column.report_remaining_missing_values(data["Transaction Date"])
     
    
    if "Discount Applied" in data.columns:
        data["Discount Applied"] = process_column.process_discount_applied(
            data["Discount Applied"]
        )

        process_column.report_remaining_missing_values(data["Discount Applied"])

    data = data.reindex(columns= ["Transaction ID",
        "Customer ID",
        "Category",
        "Item",
        "Price Per Unit",
        "Quantity",
        "Total Spent",
        "Payment Method",
        "Location",
        "Transaction Date",
        "Discount Applied"])

    
    database.transfer_data(data)
    summary_data = database.generate_summary()
    database.display_summary(summary_data)

if __name__ == "__main__":
    main()


