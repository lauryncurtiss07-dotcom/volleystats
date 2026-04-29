from decorators import non_empty_string
from exceptions import ValidationError
from managers.player_manager import PlayerManager
from models.player import Player
from ui.menu import print_menu, print_stats_table, read_choice


@non_empty_string
def validate_player_name(name: str) -> str:
    return name.strip()


def main() -> None:
    manager = PlayerManager()

    while True:
        print_menu()
        try:
            choice = read_choice()
            if choice == 1:
                name = input("Player name (or 'b' to go back): ").strip()
                if name.lower() == "b":
                    continue
                validated_name = validate_player_name(name)
                manager.add_player(Player(name=validated_name))
            elif choice == 2:
                print_stats_table(manager.iter_stats_rows())
            else:
                print("Goodbye!")
                break
        except ValidationError as err:
            print(f"Input error: {err}")
        except (EOFError, KeyboardInterrupt):
            print("\nSession ended by user. Goodbye!")
            break


if __name__ == "__main__":
    main()
