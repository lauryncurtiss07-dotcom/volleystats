from typing import Iterable

from exceptions import ValidationError


def print_menu() -> None:
    print("1) Add player")
    print("2) Show stats")
    print("3) Exit")


def read_choice() -> int:
    raw = input("Choose an option: ").strip()
    if raw not in {"1", "2", "3"}:
        raise ValidationError("Please enter 1, 2, or 3.")
    return int(raw)


def print_stats_table(rows: Iterable[tuple[int, str, int]]) -> None:
    print(f"{'#':<3} {'Name':<20} {'Score':<5}")
    print("-" * 32)
    for idx, name, score in rows:
        print(f"{idx:<3} {name:<20} {score:<5}")
