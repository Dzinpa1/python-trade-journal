# XAUUSD Trade Journal

A terminal app for logging closed gold (XAUUSD) trades and tracking performance, written with object-oriented Python.

## Run

```
python main.py
```

Requires Python 3.8+. No third-party packages.

## Features
- Add, view and delete trades (buy or sell)
- Statistics: win rate, net profit, profit factor, average, best and worst trade
- Trades saved automatically to `journal.json` and reloaded on start
- Input validation everywhere; corrupt save files are backed up, not overwritten

## Files
| File | Purpose |
|---|---|
| `trade.py` | `Trade` (abstract), `BuyTrade`, `SellTrade`, factory functions |
| `journal.py` | `Journal`: collection, statistics, save/load |
| `main.py` | Menu (`JournalApp`) and input helpers |
| `test_trade_journal.py` | Unit tests |
| `lesson_1.py` | Original starting script |

## OOP concepts shown
Classes and objects, constructors, methods, encapsulation (private attributes + properties), inheritance (`BuyTrade`/`SellTrade` extend `Trade`), polymorphism (`price_move()`), abstract base class, composition (`Journal` has trades), factory function.

## Tests
```
python -m unittest -v
```

Gold maths: 1 standard lot = 100 oz, so profit = price move x lots x 100.
