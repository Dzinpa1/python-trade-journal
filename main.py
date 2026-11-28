"""XAUUSD Trade Journal: interactive menu program.

Run with:  python main.py
"""

import math
import shutil
from pathlib import Path

from journal import Journal
from trade import create_trade


# ---------------------------------------------------------------- input helpers
# Each helper keeps asking until it gets something valid, so the rest of the
# program never has to worry about bad input.

def get_positive_number(prompt):
    """Re-prompt until one positive number is entered."""
    while True:
        try:
            number = float(input(prompt))
        except ValueError:
            print("Enter a valid number.")
            continue
        if not math.isfinite(number):
            print("Enter a valid number.")
            continue
        if number <= 0:
            print("The number must be greater than zero.")
            continue
        return number


def get_trade_type():
    while True:
        trade_type = input("buy or sell? ").strip().lower()
        if trade_type in ("buy", "sell"):
            return trade_type
        print("Please type buy or sell.")


def get_trade_number(prompt, highest):
    """Ask for a number from 1 to `highest`. Blank input means cancel (None)."""
    while True:
        text = input(prompt).strip()
        if text == "":
            return None
        if not text.isdigit():
            print("Enter a whole number, or press Enter to cancel.")
            continue
        number = int(text)
        if 1 <= number <= highest:
            return number
        print(f"Choose a number between 1 and {highest}.")


def confirm(prompt):
    while True:
        answer = input(prompt + " (y/n): ").strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("Please type y or n.")


# ------------------------------------------------------------------ the app
class JournalApp:
    """Runs the menu and connects what the user types to the Journal."""

    MENU = (
        "\n=== XAUUSD Trade Journal ===\n"
        "1. Add a trade\n"
        "2. View all trades\n"
        "3. Delete a trade\n"
        "4. Show statistics\n"
        "5. Quit"
    )

    def __init__(self, journal):
        self.__journal = journal

    def run(self):
        self.__load_saved_trades()

        # Dictionary of menu choice -> method to call.
        actions = {
            "1": self.add_trade,
            "2": self.view_trades,
            "3": self.delete_trade,
            "4": self.show_statistics,
        }

        while True:
            print(self.MENU)
            choice = input("Choose an option (1-5): ").strip()
            if choice == "5":
                print("Goodbye.")
                break
            action = actions.get(choice)
            if action is None:
                print("Invalid choice. Please enter a number from 1 to 5.")
                continue
            action()

    # ---------------------------------------------------------- menu actions
    def add_trade(self):
        print("\n-- Add a trade --")
        entry_price = get_positive_number("Enter the entry price: ")
        exit_price = get_positive_number("Enter the exit price: ")
        lot_size = get_positive_number("Enter the lot size: ")
        trade_type = get_trade_type()
        notes = input("Notes (optional): ").strip()

        try:
            trade = create_trade(trade_type, entry_price, exit_price, lot_size, notes=notes)
        except ValueError as error:  # last line of defence
            print(f"Could not create the trade: {error}")
            return

        self.__journal.add_trade(trade)
        self.__save()

        result = trade.profit()
        if result >= 0:
            print(f"Trade added. Your profit is {result:.2f}")
        else:
            print(f"Trade added. Your loss is {abs(result):.2f}")

    def view_trades(self):
        trades = self.__journal.get_trades()
        if not trades:
            print("\nNo trades yet. Choose option 1 to add one.")
            return
        print("\n-- Your trades --")
        for number, trade in enumerate(trades, start=1):
            print(f"{number:>3}. {trade}")

    def delete_trade(self):
        trades = self.__journal.get_trades()
        if not trades:
            print("\nNo trades to delete.")
            return
        self.view_trades()
        number = get_trade_number("Number of the trade to delete (Enter to cancel): ", len(trades))
        if number is None:
            print("Cancelled.")
            return
        if confirm(f"Delete trade {number}?"):
            self.__journal.remove_trade(number)
            self.__save()
            print("Trade deleted.")
        else:
            print("Cancelled.")

    def show_statistics(self):
        stats = self.__journal.summary()
        if stats["total_trades"] == 0:
            print("\nNo trades yet, so there are no statistics.")
            return

        factor = stats["profit_factor"]
        factor_text = "n/a (no losing trades)" if factor is None else f"{factor:.2f}"

        print("\n-- Statistics --")
        print(f"Total trades   : {stats['total_trades']}")
        print(f"Wins / Losses  : {stats['wins']} / {stats['losses']}")
        print(f"Win rate       : {stats['win_rate']:.1f}%")
        print(f"Net profit     : {stats['net_profit']:+.2f}")
        print(f"Gross profit   : {stats['gross_profit']:.2f}")
        print(f"Gross loss     : {stats['gross_loss']:.2f}")
        print(f"Profit factor  : {factor_text}")
        print(f"Average trade  : {stats['average_trade']:+.2f}")
        print(f"Best trade     : {stats['best_trade']:+.2f}")
        print(f"Worst trade    : {stats['worst_trade']:+.2f}")

    # --------------------------------------------------- private file helpers
    def __load_saved_trades(self):
        try:
            count = self.__journal.load()
        except ValueError as error:
            print(f"Warning: could not load saved trades. {error}")
            # Saving later would overwrite the bad file, so keep a copy first.
            backup = self.__journal.filename.with_name(self.__journal.filename.name + ".bak")
            try:
                shutil.copy2(self.__journal.filename, backup)
                print(f"A copy of the problem file was kept as {backup.name}.")
            except OSError:
                pass
            print("Starting with an empty journal.")
            return
        if count:
            print(f"Loaded {count} saved trade(s).")

    def __save(self):
        try:
            self.__journal.save()
        except OSError as error:
            print(f"Warning: could not save to {self.__journal.filename}: {error}")


def main():
    journal = Journal(Path(__file__).with_name("journal.json"))
    app = JournalApp(journal)
    try:
        app.run()
    except (KeyboardInterrupt, EOFError):
        print("\nExiting. Goodbye.")


if __name__ == "__main__":
    main()
