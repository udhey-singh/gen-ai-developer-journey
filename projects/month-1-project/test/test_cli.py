import pytest
from month_1_project import cli
import argparse
import builtins
import sys

@pytest.mark.parametrize("fake_categories,fake_payment_methods,fake_locations,message",
                          [(["milk","Milk"],["cash "],[" Store"],"1 duplicate value from categories was removed")
                           ,(["milk","Milk"," milk  "],["  cash "],["Store "],"2 duplicate values from categories were removed")])

def test_duplicate_clean_validation_options(fake_categories,fake_payment_methods,fake_locations,message,caplog):

    inputs = argparse.Namespace(categories=fake_categories,
                                    payment_methods = fake_payment_methods,
                                    locations = fake_locations)

    cli.clean_validation_options(inputs)

    assert inputs.categories == ["milk"]
    
    assert inputs.payment_methods == ["cash"]

    assert inputs.locations == ["Store"]

    result = caplog.text

    assert message in result


@pytest.mark.parametrize("fake_categories,fake_payment_methods,fake_locations,message",
                          [(["milk",""],["cash "],[" Store"],"1 blank value from categories was removed")
                           ,(["milk"," ",""],["  cash "],["Store "],"blank values from categories were removed")
                           ,([None,"milk"],["  cash "],["Store "],"1 blank value from categories was removed.")])

def test_blank_clean_validation_options(fake_categories,fake_payment_methods,fake_locations,message,caplog):

    inputs = argparse.Namespace(categories=fake_categories,
                                        payment_methods = fake_payment_methods,
                                        locations = fake_locations)
        
    cli.clean_validation_options(inputs)

    assert inputs.categories == ["milk"]
    
    assert inputs.payment_methods == ["cash"]

    assert inputs.locations == ["Store"]

    result = caplog.text

    assert message in result


def test_valid_unique_values_are_stripped_without_logging(caplog):

    inputs = argparse.Namespace(categories=["milk"],
                                        payment_methods = ["cash"],
                                        locations = ["Store"])
        
    cli.clean_validation_options(inputs)

    assert inputs.categories == ["milk"]
    
    assert inputs.payment_methods == ["cash"]

    assert inputs.locations == ["Store"]

    result = caplog.text

    assert result == ""

def test_validation_of_optional_none_values(mocker):
    inputs = argparse.Namespace(
        categories=None,
        payment_methods=None,
        locations=None,
    )

    mock_questions = mocker.patch.object(cli, "questions_to_user")

    cli.validation_of_optional(
        inputs,
        cli.default_categories,
        cli.default_payment_methods,
        cli.default_locations,
    )

    assert mock_questions.call_count == 3

    mock_questions.assert_any_call(
        inputs, (None, "categories", cli.default_categories)
    )
    mock_questions.assert_any_call(
        inputs, (None, "payment_methods", cli.default_payment_methods)
    )
    mock_questions.assert_any_call(
        inputs, (None, "locations", cli.default_locations)
    )


def test_validation_of_optional_blank_values(mocker):
    inputs = argparse.Namespace(
        categories=["", "  "],
        payment_methods=[" "],
        locations=["", "\t"],
    )

    mock_questions = mocker.patch.object(cli, "questions_to_user")

    cli.validation_of_optional(
        inputs,
        cli.default_categories,
        cli.default_payment_methods,
        cli.default_locations,
    )

    assert mock_questions.call_count == 3

    mock_questions.assert_any_call(
        inputs, (inputs.categories, "categories", cli.default_categories)
    )
    mock_questions.assert_any_call(
        inputs, (inputs.payment_methods, "payment_methods", cli.default_payment_methods)
    )
    mock_questions.assert_any_call(
        inputs, (inputs.locations, "locations", cli.default_locations)
    )


def test_validation_of_optional_usable_values(mocker):
    inputs = argparse.Namespace(
        categories=["Food", " "],
        payment_methods=["Cash"],
        locations=["Online", ""],
    )

    mock_questions = mocker.patch.object(cli, "questions_to_user")

    cli.validation_of_optional(
        inputs,
        cli.default_categories,
        cli.default_payment_methods,
        cli.default_locations,
    )

    mock_questions.assert_not_called()


def test_custom_blanks_non_blanks_question_to_user(capsys,mocker):

    fake_input = mocker.patch.object(builtins,"input")

    fake_input.side_effect = ["custom"," ,  ","custom","value,  "]

    inputs = argparse.Namespace(
            categories=[])

    cli.questions_to_user(
        inputs,
        (inputs.categories, "categories", cli.default_categories),
    )
    result = capsys.readouterr()

    assert "No usable values were provided. Please enter at least one non-empty value." == result.out.strip()

    assert fake_input.call_args_list == [mocker.call("No usable categories were provided through the command line, what would you like to do? " \
    "Enter custom to provide new list, default to use the project's default values or exit to stop the program"),
    mocker.call("Please provide the supported categories separated by commas:"),
    mocker.call("No usable categories were provided through the command line, what would you like to do? " \
    "Enter custom to provide new list, default to use the project's default values or exit to stop the program"),
    mocker.call("Please provide the supported categories separated by commas:")]
    
    assert inputs.categories == ["value"]

def test_default_question_to_user(mocker):
    fake_input = mocker.patch.object(builtins, "input")
    fake_input.return_value = "default"

    inputs = argparse.Namespace(categories=[])

    cli.questions_to_user(
        inputs,
        (inputs.categories, "categories", cli.default_categories)
    )

    assert inputs.categories == cli.default_categories
    fake_input.assert_called_once()

def test_exit_question_to_user(mocker):
    fake_input = mocker.patch.object(builtins, "input")
    fake_input.return_value = "exit"

    inputs = argparse.Namespace(categories=[])

    with pytest.raises(SystemExit) as exc_info:
        cli.questions_to_user(
            inputs,
            (inputs.categories, "categories", cli.default_categories)
        )

    assert exc_info.value.code == (
        "A validation list is required for categories. "
        "No list was provided and the project default was declined. Exiting."
    )
    fake_input.assert_called_once()

def test_invalid_choice_question_to_user(capsys, mocker):
    fake_input = mocker.patch.object(builtins, "input")
    fake_input.side_effect = ["invalid", "default"]

    inputs = argparse.Namespace(categories=[])

    cli.questions_to_user(
        inputs,
        (inputs.categories, "categories", cli.default_categories)
    )

    result = capsys.readouterr()

    assert result.out.strip() == "please respond with custom or default or exit"
    assert inputs.categories == cli.default_categories
    assert fake_input.call_count == 2



# get_inputs integration test 


def test_get_inputs(monkeypatch, mocker):

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "cli.py",
            "sales.csv",
            "-c", "Food", "Milk Products",
            "-c", "Food",
            "-p", "Cash", "Digital Wallet",
            "-p", "Cash",
            "-l", "", "  "
        ]
    )

    fake_input = mocker.patch.object(builtins, "input")
    fake_input.side_effect = ["custom", "Online, In-store, Online"]

    result = cli.get_inputs()

    assert result == argparse.Namespace(
        csv_file="sales.csv",
        categories=["Food", "Milk Products"],
        payment_methods=["Cash", "Digital Wallet"],
        locations=["Online", "In-store"]
    )

    assert fake_input.call_count == 2