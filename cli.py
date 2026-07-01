"""
cli.py
------
Command-line entry point for the trading bot.

Two ways to use it:

1. Flags (fast, scriptable):
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000

2. Interactive mode (guided prompts, no flags needed):
    python cli.py
    -> walks you through each field with validation and a final confirmation
"""

import argparse
import sys

from bot.orders import place_order
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
)
from bot.logging_config import get_logger

logger = get_logger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Simple trading bot for Binance Futures Testnet (USDT-M). "
                     "Run with no flags for an interactive guided mode."
    )
    parser.add_argument("--symbol", required=False, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=False, choices=["BUY", "SELL", "buy", "sell"], help="Order side")
    parser.add_argument(
        "--type", required=False, dest="order_type",
        choices=["MARKET", "LIMIT", "market", "limit"], help="Order type"
    )
    parser.add_argument("--quantity", required=False, type=float, help="Order quantity")
    parser.add_argument("--price", required=False, type=float, default=None, help="Price (required for LIMIT orders)")
    return parser


# --------------------------------------------------------------------------
# Interactive mode
# --------------------------------------------------------------------------

def _ask(prompt: str, validator, *validator_args):
    """
    Repeatedly asks `prompt` until the answer passes `validator`.
    validator is one of the functions from bot.validators - it raises
    ValueError on bad input, which we catch and show back to the user.
    """
    while True:
        raw = input(prompt).strip()
        try:
            return validator(raw, *validator_args) if validator_args else validator(raw)
        except ValueError as e:
            print(f"  ⚠️  {e}\n")


def _ask_menu(prompt: str, options: list) -> str:
    """Numbered menu picker - user types a number instead of free text."""
    while True:
        print(prompt)
        for i, opt in enumerate(options, start=1):
            print(f"  {i}. {opt}")
        choice = input("Choose a number: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(options):
            return options[int(choice) - 1]
        print(f"  ⚠️  Please enter a number between 1 and {len(options)}.\n")


def interactive_mode():
    print("=" * 50)
    print(" Binance Futures Testnet — Interactive Order Entry")
    print("=" * 50)
    print("(Press Ctrl+C at any time to cancel)\n")

    try:
        symbol = _ask("Symbol (e.g. BTCUSDT): ", validate_symbol)
        side = _ask_menu("\nSide:", ["BUY", "SELL"])
        order_type = _ask_menu("\nOrder type:", ["MARKET", "LIMIT"])
        quantity = _ask("Quantity (e.g. 0.01): ", lambda v: validate_quantity(float(v)))

        price = None
        if order_type == "LIMIT":
            price = _ask("Price (e.g. 60000): ", lambda v: validate_price(float(v), order_type))

        # Final confirmation before sending anything to Binance
        print("\n--- Please confirm ---")
        print(f"  Symbol:   {symbol}")
        print(f"  Side:     {side}")
        print(f"  Type:     {order_type}")
        print(f"  Quantity: {quantity}")
        if price is not None:
            print(f"  Price:    {price}")
        confirm = input("\nSubmit this order? [y/N]: ").strip().lower()

        if confirm != "y":
            print("Cancelled — no order was sent.")
            return

        place_order(symbol=symbol, side=side, order_type=order_type, quantity=quantity, price=price)

    except (KeyboardInterrupt, EOFError):
        print("\nCancelled — no order was sent.")


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------

def main():
    parser = build_parser()
    args = parser.parse_args()

    # If no flags were given at all, drop into interactive mode
    if not any([args.symbol, args.side, args.order_type, args.quantity, args.price]):
        interactive_mode()
        return

    # Otherwise, flags are required to form a complete order
    missing = [
        name for name, val in [
            ("--symbol", args.symbol), ("--side", args.side),
            ("--type", args.order_type), ("--quantity", args.quantity),
        ] if val is None
    ]
    if missing:
        parser.error(f"Missing required flag(s): {', '.join(missing)} "
                     f"(or run with no flags at all for interactive mode)")

    try:
        place_order(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
        )
    except Exception as e:
        # Final safety net - anything unexpected gets logged instead of crashing raw
        logger.exception("Unhandled error in CLI: %s", e)
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
