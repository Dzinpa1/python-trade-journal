"""Automated tests. Run with:  python -m unittest -v"""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from journal import Journal
from main import JournalApp
from trade import BuyTrade, SellTrade, Trade, create_trade, trade_from_dict


class TradeTests(unittest.TestCase):
    def test_buy_profit(self):
        # (2650.50 - 2640.20) * 0.1 lot * 100 oz = 103.00
        self.assertAlmostEqual(BuyTrade(2640.20, 2650.50, 0.1).profit(), 103.0)

    def test_sell_profit(self):
        self.assertAlmostEqual(SellTrade(2650.50, 2640.20, 0.1).profit(), 103.0)

    def test_losses_are_negative(self):
        self.assertLess(BuyTrade(2650, 2640, 1).profit(), 0)
        self.assertLess(SellTrade(2640, 2650, 1).profit(), 0)

    def test_outcome(self):
        self.assertEqual(BuyTrade(10, 11, 1).outcome(), "WIN")
        self.assertEqual(BuyTrade(10, 9, 1).outcome(), "LOSS")
        self.assertEqual(BuyTrade(10, 10, 1).outcome(), "BREAKEVEN")

    def test_polymorphism_same_call_different_result(self):
        trades = [BuyTrade(100, 110, 1), SellTrade(100, 110, 1)]
        self.assertEqual([t.profit() for t in trades], [1000.0, -1000.0])

    def test_base_class_cannot_be_created(self):
        with self.assertRaises(TypeError):
            Trade(1, 2, 1)

    def test_validation_in_constructor(self):
        for bad in (0, -5, "abc", None, float("nan"), float("inf")):
            with self.assertRaises(ValueError, msg=f"value {bad!r}"):
                BuyTrade(bad, 100, 1)

    def test_validation_in_setter(self):
        trade = BuyTrade(100, 110, 1)
        with self.assertRaises(ValueError):
            trade.lot_size = -1
        self.assertEqual(trade.lot_size, 1.0)  # unchanged after the failed set

    def test_date_is_read_only(self):
        trade = BuyTrade(100, 110, 1)
        with self.assertRaises(AttributeError):
            trade.date = "2000-01-01"

    def test_private_attribute_is_hidden(self):
        trade = BuyTrade(100, 110, 1)
        self.assertFalse(hasattr(trade, "__entry_price"))

    def test_factory(self):
        self.assertIsInstance(create_trade(" BUY ", 1, 2, 1), BuyTrade)
        self.assertIsInstance(create_trade("sell", 1, 2, 1), SellTrade)
        with self.assertRaises(ValueError):
            create_trade("hold", 1, 2, 1)

    def test_dict_round_trip(self):
        original = SellTrade(2650.5, 2640.2, 0.1, notes="London open")
        copy = trade_from_dict(original.to_dict())
        self.assertIsInstance(copy, SellTrade)
        self.assertEqual(copy.to_dict(), original.to_dict())


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name) / "journal.json"
        self.journal = Journal(self.path)

    def tearDown(self):
        self.folder.cleanup()

    def test_add_and_remove(self):
        self.journal.add_trade(BuyTrade(1, 2, 1))
        self.journal.add_trade(SellTrade(2, 1, 1))
        self.assertEqual(len(self.journal), 2)
        self.journal.remove_trade(1)
        self.assertEqual(len(self.journal), 1)
        with self.assertRaises(IndexError):
            self.journal.remove_trade(5)
        with self.assertRaises(IndexError):
            self.journal.remove_trade(0)

    def test_only_trades_allowed(self):
        with self.assertRaises(TypeError):
            self.journal.add_trade("not a trade")

    def test_get_trades_returns_a_copy(self):
        self.journal.add_trade(BuyTrade(1, 2, 1))
        self.journal.get_trades().clear()
        self.assertEqual(len(self.journal), 1)

    def test_summary(self):
        # profits: +1000, -500, +500 -> wins 2, losses 1
        self.journal.add_trade(BuyTrade(100, 110, 1))
        self.journal.add_trade(BuyTrade(100, 95, 1))
        self.journal.add_trade(SellTrade(100, 95, 1))
        s = self.journal.summary()
        self.assertEqual(s["total_trades"], 3)
        self.assertEqual((s["wins"], s["losses"]), (2, 1))
        self.assertAlmostEqual(s["win_rate"], 200 / 3)
        self.assertAlmostEqual(s["net_profit"], 1000.0)
        self.assertAlmostEqual(s["profit_factor"], 3.0)
        self.assertAlmostEqual(s["best_trade"], 1000.0)
        self.assertAlmostEqual(s["worst_trade"], -500.0)

    def test_summary_empty_and_no_losses(self):
        s = self.journal.summary()
        self.assertEqual(s["total_trades"], 0)
        self.assertIsNone(s["best_trade"])
        self.journal.add_trade(BuyTrade(1, 2, 1))
        self.assertIsNone(self.journal.summary()["profit_factor"])

    def test_save_and_load(self):
        self.journal.add_trade(BuyTrade(100, 110, 0.5, notes="a"))
        self.journal.add_trade(SellTrade(100, 90, 1))
        self.journal.save()

        fresh = Journal(self.path)
        self.assertEqual(fresh.load(), 2)
        self.assertEqual(
            [t.to_dict() for t in fresh.get_trades()],
            [t.to_dict() for t in self.journal.get_trades()],
        )

    def test_load_missing_file(self):
        self.assertEqual(self.journal.load(), 0)

    def test_load_bad_files(self):
        for text in ("not json", '{"a": 1}', '[{"type": "buy"}]', '[{"type": "hold", "entry_price": 1, "exit_price": 2, "lot_size": 1}]'):
            self.path.write_text(text)
            self.journal.add_trade(BuyTrade(1, 2, 1))
            with self.assertRaises(ValueError, msg=text):
                self.journal.load()
            self.assertEqual(len(self.journal), 1, "journal must be untouched on failure")
            self.journal.remove_trade(1)


class MenuTests(unittest.TestCase):
    """Drive the whole menu by faking what the user types."""

    def run_app(self, typed, filename):
        journal = Journal(filename)
        output = io.StringIO()
        with patch("builtins.input", side_effect=typed), redirect_stdout(output):
            JournalApp(journal).run()
        return journal, output.getvalue()

    def test_full_session_with_bad_input(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "journal.json"
            typed = [
                "9", "abc", "",             # invalid menu choices
                "1",                        # add a trade...
                "abc", "-5", "2640.20",     # entry: bad, bad, good
                "2650.50",                  # exit
                "0", "0.1",                 # lot: bad, good
                "hold", "BUY",              # type: bad, good
                "London open",              # notes
                "2",                        # view
                "4",                        # statistics
                "3", "x", "7", "1", "maybe", "n",   # delete: bad, out of range, pick 1, bad confirm, cancel
                "3", "1", "y",              # delete for real
                "2",                        # view (empty)
                "5",                        # quit
            ]
            journal, out = self.run_app(typed, path)

            self.assertIn("Invalid choice", out)
            self.assertIn("Enter a valid number.", out)
            self.assertIn("The number must be greater than zero.", out)
            self.assertIn("Please type buy or sell.", out)
            self.assertIn("Your profit is 103.00", out)
            self.assertIn("Win rate       : 100.0%", out)
            self.assertIn("Choose a number between 1 and 1.", out)
            self.assertIn("Trade deleted.", out)
            self.assertIn("No trades yet", out)
            self.assertIn("Goodbye.", out)
            self.assertEqual(len(journal), 0)
            self.assertEqual(json.loads(path.read_text()), [])

    def test_trades_persist_between_runs(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "journal.json"
            self.run_app(["1", "100", "90", "1", "sell", "", "5"], path)
            journal, out = self.run_app(["5"], path)
            self.assertIn("Loaded 1 saved trade(s).", out)
            self.assertEqual(len(journal), 1)

    def test_corrupt_file_is_backed_up(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "journal.json"
            path.write_text("garbage")
            journal, out = self.run_app(["5"], path)
            self.assertIn("Warning: could not load", out)
            self.assertEqual((Path(folder) / "journal.json.bak").read_text(), "garbage")


if __name__ == "__main__":
    unittest.main()
