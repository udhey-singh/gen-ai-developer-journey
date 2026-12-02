from types import SimpleNamespace
import pandas as pd
import pytest
import month_1_project.main as main_module


@pytest.fixture
def database_mocks(mocker):
    summary = {"test": "summary"}

    mocks = {
        "transfer_data": mocker.MagicMock(),
        "generate_summary": mocker.MagicMock(return_value=summary),
        "display_summary": mocker.MagicMock(),
    }

    for name, mock in mocks.items():
        mocker.patch.object(
            main_module.database,
            name,
            new=mock,
        )

    mocks["summary"] = summary

    return mocks

@pytest.mark.parametrize(
    "include_discount",
    [True, False],
    ids=["discount-present", "discount-absent"],
)
def test_main_processes_csv_and_transfers_cleaned_data(
    tmp_path, mocker, database_mocks, include_discount
):
    raw_data = {
        " transaction id ": ["T001"],
        "CUSTOMER ID": ["C001"],
        "category": ["Food"],
        " item ": ["Apple"],
        "PRICE PER UNIT": [2.5],
        "quantity": [2],
        "total spent": [5.0],
        "PAYMENT METHOD": ["Cash"],
        "location": ["Online"],
        "TRANSACTION DATE": ["2025-01-15"],
        "Unexpected Column": ["Ignore this"],
    }

    if include_discount:
        raw_data["discount applied"] = [False]

    csv_path = tmp_path / "sales.csv"
    pd.DataFrame(raw_data).to_csv(csv_path, index=False)

    args = SimpleNamespace(
        csv_file=str(csv_path),
        categories=["Food"],
        payment_methods=["Cash"],
        locations=["Online"],
    )

    mocker.patch.object(
    main_module.cli,
    "get_inputs",
    return_value=args,
)

    main_module.main()

    database_mocks["transfer_data"].assert_called_once()
    database_mocks["generate_summary"].assert_called_once_with()
    database_mocks["display_summary"].assert_called_once_with(
        database_mocks["summary"]
    )

    transferred_data = database_mocks["transfer_data"].call_args.args[0]

    expected_columns = [
        "Transaction ID",
        "Customer ID",
        "Category",
        "Item",
        "Price Per Unit",
        "Quantity",
        "Total Spent",
        "Payment Method",
        "Location",
        "Transaction Date",
        "Discount Applied",
    ]

    assert list(transferred_data.columns) == expected_columns
    assert len(transferred_data) == 1

    assert transferred_data.loc[0, "Transaction ID"] == "T001"
    assert transferred_data.loc[0, "Customer ID"] == "C001"
    assert transferred_data.loc[0, "Category"] == "Food"
    assert transferred_data.loc[0, "Item"] == "Apple"
    assert transferred_data.loc[0, "Price Per Unit"] == 2.5
    assert transferred_data.loc[0, "Quantity"] == 2
    assert transferred_data.loc[0, "Total Spent"] == 5.0
    assert transferred_data.loc[0, "Payment Method"] == "Cash"
    assert transferred_data.loc[0, "Location"] == "Online"

    assert "Unexpected Column" not in transferred_data.columns

    if include_discount:
        assert not bool(transferred_data.loc[0, "Discount Applied"])
    else:
        assert pd.isna(transferred_data.loc[0, "Discount Applied"])


def test_main_stops_when_csv_is_empty(
    tmp_path, mocker, database_mocks
):
    csv_path = tmp_path / "empty.csv"

    columns = (
        main_module.process_column.REQUIRED_COLUMNS
        | main_module.process_column.OPTIONAL_COLUMNS
    )

    pd.DataFrame(columns=sorted(columns)).to_csv(csv_path, index=False)

    args = SimpleNamespace(
        csv_file=str(csv_path),
        categories=["Food"],
        payment_methods=["Cash"],
        locations=["Online"],
    )

    mocker.patch.object(
    main_module.cli,
    "get_inputs",
    return_value=args,
)

    with pytest.raises(SystemExit) as exc_info:
        main_module.main()

    assert exc_info.value.code == (
        "The CSV file is empty and contains no data to process, "
        "the program is stopping"
    )

    database_mocks["transfer_data"].assert_not_called()
    database_mocks["generate_summary"].assert_not_called()
    database_mocks["display_summary"].assert_not_called()

def test_main_processes_csv_without_extra_columns(
    tmp_path, mocker, database_mocks
):
    raw_data = {
        " transaction id ": ["T001"],
        "CUSTOMER ID": ["C001"],
        "category": ["Food"],
        " item ": ["Apple"],
        "PRICE PER UNIT": [2.5],
        "quantity": [2],
        "total spent": [5.0],
        "PAYMENT METHOD": ["Cash"],
        "location": ["Online"],
        "TRANSACTION DATE": ["2025-01-15"],
        "discount applied": [False],
    }

    csv_path = tmp_path / "sales.csv"
    pd.DataFrame(raw_data).to_csv(csv_path, index=False)

    args = SimpleNamespace(
        csv_file=str(csv_path),
        categories=["Food"],
        payment_methods=["Cash"],
        locations=["Online"],
    )

    mocker.patch.object(
    main_module.cli,
    "get_inputs",
    return_value=args,
)

    main_module.main()

    database_mocks["transfer_data"].assert_called_once()

    transferred_data = (
        database_mocks["transfer_data"].call_args.args[0]
    )

    assert len(transferred_data) == 1
    assert len(transferred_data.columns) == 11
    assert "Transaction ID" in transferred_data.columns
    assert "Unexpected Column" not in transferred_data.columns