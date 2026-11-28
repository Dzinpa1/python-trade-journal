"""The Journal class: keeps a collection of trades, works out statistics,
and saves/loads them from a JSON file."""

import json
from pathlib import Path

from trade import Trade, trade_from_dict


class Journal:
    """A collection of Trade objects (composition: a Journal HAS trades)."""

    def __init__(self, filename="journal.json"):
        self.__filename = Path(filename)
        self.__trades = []  # private: only Journal's own methods touch this

    # ------------------------------------------------------------- basics
    @property
    def filename(self):
        return self.__filename

    def __len__(self):
        return len(self.__trades)

    def get_trades(self):
        """Return a COPY of the list so outside code cannot change ours."""
        return list(self.__trades)

    def add_trade(self, trade):
        if not isinstance(trade, Trade):
            raise TypeError("Only Trade objects can be added to the journal.")
        self.__trades.append(trade)

    def remove_trade(self, number):
        """Remove trade by its 1-based number (as shown on screen)."""
        if not 1 <= number <= len(self.__trades):
            raise IndexError("There is no trade with that number.")
        return self.__trades.pop(number - 1)

    # --------------------------------------------------------- statistics
    def summary(self):
        """Return the key performance numbers as a dictionary."""
        profits = [trade.profit() for trade in self.__trades]
        wins = [p for p in profits if p > 0]
        losses = [p for p in profits if p < 0]

        gross_profit = sum(wins)
        gross_loss = abs(sum(losses))
        total = len(profits)

        return {
            "total_trades": total,
            "wins": len(wins),
            "losses": len(losses),
            "win_rate": (len(wins) / total * 100) if total else 0.0,
            "net_profit": sum(profits),
            "gross_profit": gross_profit,
            "gross_loss": gross_loss,
            # With no losing trades the ratio is undefined, so use None.
            "profit_factor": (gross_profit / gross_loss) if gross_loss else None,
            "average_trade": (sum(profits) / total) if total else 0.0,
            "best_trade": max(profits) if profits else None,
            "worst_trade": min(profits) if profits else None,
        }

    # ------------------------------------------------------ save and load
    def save(self):
        data = [trade.to_dict() for trade in self.__trades]
        with open(self.__filename, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)

    def load(self):
        """Replace the journal's trades with the ones in the file.

        Returns how many trades were loaded (0 if there is no file yet).
        Raises ValueError if the file exists but its contents are bad.
        The journal is only changed if EVERY trade in the file is valid.
        """
        if not self.__filename.exists():
            return 0

        try:
            with open(self.__filename, "r", encoding="utf-8") as file:
                data = json.load(file)
        except json.JSONDecodeError:
            raise ValueError(f"{self.__filename.name} is not valid JSON.") from None

        if not isinstance(data, list):
            raise ValueError(f"{self.__filename.name} should contain a list of trades.")

        loaded = []
        for position, item in enumerate(data, start=1):
            try:
                loaded.append(trade_from_dict(item))
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError(f"Trade #{position} in the file is invalid: {error}") from None

        self.__trades = loaded
        return len(loaded)
