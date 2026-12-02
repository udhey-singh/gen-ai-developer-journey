import argparse
import logging
from month_1_project import logger_config

logger = logging.getLogger(__name__)

default_categories = [
    "Electric household essentials",
    "Furniture",
    "Food",
    "Milk Products",
    "Butchers",
    "Beverages",
    "Computers and electric accessories",
    "Patisserie",
]
default_payment_methods = [
    "Cash",
    "Digital Wallet",
    "Credit Card",
]
default_locations = [
    "Online",
    "In-store",
]


def get_inputs() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Process, clean, and validate retail sales data from a CSV file."
    )

    parser.add_argument(
        "csv_file", help="Path to the csv file to be processed"
    )

    parser.add_argument(
        "-c",
        "--categories",
        help="Categories to use for validation. Provide one or more space-separated values; "
        "enclose values containing spaces in quotes",
        action="extend",
        nargs="+",
    )

    parser.add_argument(
        "-p",
        "--payment_methods",
        help="Payment methods to use for validation. Provide one or more space-separated values;"
        "enclose values containing spaces in quotes.",
        action="extend",
        nargs="+",
    )

    parser.add_argument(
        "-l",
        "--locations",
        help="Locations to use for validation. Provide one or more space-separated values;"
        "enclose values containing spaces in quotes.",
        action="extend",
        nargs="+",
    )

    inputs = parser.parse_args()

    validation_of_optional(
        inputs,
        default_categories,
        default_payment_methods,
        default_locations,
    )

    clean_validation_options(inputs)

    return inputs



def is_blank(optionals: list[str]) -> bool:
    """returns True if all values are blank else False"""
    return not any(value.strip() for value in optionals)


def questions_to_user(
    inputs: argparse.Namespace,
    arg: tuple[list[str] | None, str, list[str]],
) -> None:
    
    while True:
        response_for_list = (
            input(
                f"No usable {arg[1]} were provided through the command line, what would you like to do? Enter custom to provide new list, default to use the project's default values or exit to stop the program"
            )
            .strip()
            .lower()
        )

        if response_for_list == "custom":
            custom_values = [
                value.strip()
                for value in input(
                    f"Please provide the supported {arg[1]} separated by commas:"
                ).split(",")
                if value.strip()
            ]

            if not custom_values:
                print(
                    "No usable values were provided. Please enter at least one non-empty value."
                )
                continue

            setattr(inputs, arg[1], custom_values)
            break
        elif response_for_list == "default":
            setattr(inputs, arg[1], arg[2])
            break
        elif response_for_list == "exit":
            raise SystemExit(
                f"A validation list is required for {arg[1]}. No list was provided and the project default was declined. Exiting."
            )
        else:
            print("please respond with custom or default or exit")


def validation_of_optional(
    inputs: argparse.Namespace,
    categories: list[str],
    payment_methods: list[str],
    locations: list[str],
) -> None:
    """checks each input, if it is None or have only blank values then moves to interactive part"""
    optionals: list[tuple[list[str] | None, str, list[str]]] = [
        (inputs.categories, "categories", categories),
        (inputs.payment_methods, "payment_methods", payment_methods),
        (inputs.locations, "locations", locations),
    ]
    for arg in optionals:
        current_values = arg[0]
        if current_values is None or is_blank(current_values):
            questions_to_user(inputs, arg)


def clean_validation_options(args: argparse.Namespace) -> None:
    """removes duplicates and blanks from inputs"""
    
    optionals: list[tuple[list[str | None], str]] = [
        (args.categories, "categories"),
        (args.payment_methods, "payment_methods"),
        (args.locations, "locations"),
    ]
    for arg in optionals:
        
        # Track items using their cleaned form, but keep the original elements
        seen_cleaned:set[str] = set()
        cleaned:list[str] = []

        blank_removed = 0
        duplicate_removed = 0

        for element in arg[0]:

            if element is None:
                blank_removed += 1
                continue
                
            cleaned_el = element.strip().lower()
            
            if not cleaned_el:
                blank_removed += 1

            elif cleaned_el in seen_cleaned:
                duplicate_removed += 1
            
            else:
                seen_cleaned.add(cleaned_el)
                cleaned.append(element.strip())

       
        if blank_removed > 1:
            logger.warning(f"{blank_removed} blank values from {arg[1]} were removed.")
        elif blank_removed == 1:
            logger.warning(f"1 blank value from {arg[1]} was removed.")

        
        if duplicate_removed > 1:
            logger.warning(f"{duplicate_removed} duplicate values from {arg[1]} were removed.")
        elif duplicate_removed == 1:
            logger.warning(f"1 duplicate value from {arg[1]} was removed.")
            
        setattr(args,arg[1],cleaned)