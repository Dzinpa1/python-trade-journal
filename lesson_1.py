# Re-prompt until one positive number is entered.
def get_positive_number(prompt):
    while True:
        try:
            number = float(input(prompt))
        except ValueError:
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

entry_price = get_positive_number("Enter the entry price: ")
exit_price = get_positive_number("Enter the exit price: ")
lot_size = get_positive_number("Enter the lot size: ")
trade_type = get_positive_number()

if trade_type == "buy":
    result = (exit_price - entry_price) * lot_size * 100
elif trade_type == "sell":
    result = (entry_price - exit_price) * lot_size * 100
if result >= 0:
    print(f"Your profit is {result:.2f}")
else:
    print(f"Your loss is {abs(result):.2f}")