"""Trade classes for the XAUUSD trade journal.

Class layout:
    Trade (abstract base class)
     |-- BuyTrade   (profits when price goes UP)
     |-- SellTrade  (profits when price goes DOWN)
"""

import math
from abc import ABC, abstractmethod
from datetime import datetime


class Trade(ABC):
    """One closed trade. Holds the shared data and behaviour.

    You cannot create a plain Trade; you create a BuyTrade or a SellTrade.
    """

    CONTRACT_SIZE = 100  # class attribute: ounces of gold in 1 standard lot
    DIRECTION = None     # each subclass sets this to "buy" or "sell"

    # ---------------------------------------------------------------- setup
    def __init__(self, entry_price, exit_price, lot_size, date=None, notes=""):
        # These assignments go through the property setters below,
        # so bad values are rejected the moment a Trade is created.
        self.entry_price = entry_price
        self.exit_price = exit_price
        self.lot_size = lot_size
        self.__date = date if date else datetime.now().strftime("%Y-%m-%d %H:%M")
        self.notes = str(notes).strip()

    # ----------------------------------------------------------- validation
    @staticmethod
    def _check_positive(value, label):
        """Return value as a float, or raise ValueError if it is unusable."""
        try:
            number = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"{label} must be a number.") from None
        if not math.isfinite(number):
            raise ValueError(f"{label} must be a real number.")
        if number <= 0:
            raise ValueError(f"{label} must be greater than zero.")
        return number

    # ------------------------------------------------ encapsulated attributes
    # The double underscore makes the real storage private to this class.
    # Everything else must go through these properties.
    @property
    def entry_price(self):
        return self.__entry_price

    @entry_price.setter
    def entry_price(self, value):
        self.__entry_price = self._check_positive(value, "Entry price")

    @property
    def exit_price(self):
        return self.__exit_price

    @exit_price.setter
    def exit_price(self, value):
        self.__exit_price = self._check_positive(value, "Exit price")

    @property
    def lot_size(self):
        return self.__lot_size

    @lot_size.setter
    def lot_size(self, value):
        self.__lot_size = self._check_positive(value, "Lot size")

    @property
    def date(self):
        """Read-only: a trade's date should not change after it is created."""
        return self.__date

    @property
    def direction(self):
        return self.DIRECTION

    # ------------------------------------------------------------ behaviour
    @abstractmethod
    def price_move(self):
        """Price points gained (+) or lost (-). Each subclass decides how."""

    def profit(self):
        """Money made (+) or lost (-). Same formula for every trade type."""
        return self.price_move() * self.lot_size * self.CONTRACT_SIZE

    def outcome(self):
        result = self.profit()
        if result > 0:
            return "WIN"
        if result < 0:
            return "LOSS"
        return "BREAKEVEN"

    # ------------------------------------------------------ saving / display
    def to_dict(self):
        """Plain-dictionary form of the trade, ready to be saved as JSON."""
        return {
            "type": self.DIRECTION,
            "entry_price": self.entry_price,
            "exit_price": self.exit_price,
            "lot_size": self.lot_size,
            "date": self.date,
            "notes": self.notes,
        }

    def __str__(self):
        text = (
            f"{self.date} | {self.DIRECTION.upper():<4} | "
            f"in {self.entry_price:.2f} out {self.exit_price:.2f} | "
            f"{self.lot_size:g} lot | {self.profit():+.2f} ({self.outcome()})"
        )
        if self.notes:
            text += f" | {self.notes}"
        return text

    def __repr__(self):
        return (
            f"{type(self).__name__}(entry_price={self.entry_price}, "
            f"exit_price={self.exit_price}, lot_size={self.lot_size})"
        )


class BuyTrade(Trade):
    """A long trade: you profit when the exit price is ABOVE the entry."""

    DIRECTION = "buy"

    def price_move(self):
        return self.exit_price - self.entry_price


class SellTrade(Trade):
    """A short trade: you profit when the exit price is BELOW the entry."""

    DIRECTION = "sell"

    def price_move(self):
        return self.entry_price - self.exit_price


# Lookup table: the word the user types -> the class to build.
TRADE_TYPES = {"buy": BuyTrade, "sell": SellTrade}


def create_trade(direction, entry_price, exit_price, lot_size, date=None, notes=""):
    """Factory: build the right kind of Trade from a 'buy'/'sell' word."""
    key = str(direction).strip().lower()
    if key not in TRADE_TYPES:
        raise ValueError("Trade type must be 'buy' or 'sell'.")
    return TRADE_TYPES[key](entry_price, exit_price, lot_size, date, notes)


def trade_from_dict(data):
    """Rebuild a Trade from the dictionary made by Trade.to_dict()."""
    return create_trade(
        data["type"],
        data["entry_price"],
        data["exit_price"],
        data["lot_size"],
        data.get("date"),
        data.get("notes", ""),
    )
