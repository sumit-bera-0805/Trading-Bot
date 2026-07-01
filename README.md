# Simple Trading Bot — Binance Futures Testnet (USDT-M)

A small, well-structured Python CLI tool that places MARKET and LIMIT
orders on the Binance Futures Testnet.

## Project Structure

```
trading_bot/
  bot/
    __init__.py
    client.py          # Talks to Binance (the only file that knows about the API)
    orders.py           # Validates input, calls client, prints/logs results
    validators.py        # Checks CLI input is sane before we send it anywhere
    logging_config.py    # One shared logger, writes to logs/trading_bot.log
  cli.py                 # Command-line entry point (argparse)
  requirements.txt
  logs/
    trading_bot.log      # Created automatically when you run the bot
  README.md
```

**Why split like this?** Each file has one job. If you wanted to swap
`python-binance` for raw `requests` calls later, you'd only touch
`client.py` — nothing else changes.

## 1. Setup

### Step 1 — Create a Testnet account
1. Go to https://testnet.binancefuture.com
2. Log in with a GitHub account (this is how the testnet works — no separate signup).
3. Go to **API Key** management and generate an API Key + Secret.
4. You'll also want some testnet USDT — the testnet UI has a faucet/balance option for this.

### Step 2 — Install dependencies
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Step 3 — Set your API credentials
The bot reads credentials from environment variables (never hard-code keys):

```bash
export BINANCE_API_KEY="your_testnet_api_key"
export BINANCE_API_SECRET="your_testnet_api_secret"
```

On Windows (PowerShell):
```powershell
$env:BINANCE_API_KEY="your_testnet_api_key"
$env:BINANCE_API_SECRET="your_testnet_api_secret"
```

## 2. Running the Bot

### Market order
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Limit order
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000
```

### Interactive mode (no flags needed)
Just run the script with no arguments and it walks you through each field:
```bash
python cli.py
```
```
==================================================
 Binance Futures Testnet — Interactive Order Entry
==================================================
(Press Ctrl+C at any time to cancel)

Symbol (e.g. BTCUSDT): BTCUSDT

Side:
  1. BUY
  2. SELL
Choose a number: 1

Order type:
  1. MARKET
  2. LIMIT
Choose a number: 1
Quantity (e.g. 0.01): 0.01

--- Please confirm ---
  Symbol:   BTCUSDT
  Side:     BUY
  Type:     MARKET
  Quantity: 0.01

Submit this order? [y/N]: y
```
Bad input (e.g. a non-numeric quantity, or a symbol with spaces) is caught and
re-prompted immediately, with a short explanation of what went wrong — you never
get a raw crash. There's always a final yes/no confirmation before anything is
actually sent to Binance.

### Example output
```
--- Order Request ---
Symbol:    BTCUSDT
Side:      BUY
Type:      MARKET
Quantity:  0.01
----------------------

--- Order Response ---
Order ID:     123456789
Status:       FILLED
Executed Qty: 0.01
Avg Price:    60123.40
-----------------------

✅ Order placed successfully.
```

## 3. Logging

Every run appends to `logs/trading_bot.log`, including:
- the outgoing request (symbol, side, type, quantity, price)
- the raw API response
- any errors (bad input, Binance API errors, network failures)

The console only shows clean, high-level messages (INFO+); full request/response
detail (DEBUG level) goes only to the log file, so the log stays useful without
being noisy in the terminal.

Sample log lines (actual format produced by the app — verified locally with a
mocked client since this dev environment has no internet access; run the two
commands above yourself against the real testnet to produce the log files
required in the deliverables):
```
2026-07-01 05:46:02 | INFO     | bot.orders | Placing order | symbol=BTCUSDT side=BUY type=MARKET qty=0.01 price=None
2026-07-01 05:46:02 | INFO     | bot.client | Initialized Binance Futures Testnet client (base_url=https://testnet.binancefuture.com)
2026-07-01 05:46:02 | DEBUG    | bot.client | Sending order request: {'symbol': 'BTCUSDT', 'side': 'BUY', 'type': 'MARKET', 'quantity': 0.01}
2026-07-01 05:46:02 | DEBUG    | bot.client | Received order response: {'orderId': 999, 'status': 'FILLED', 'executedQty': '0.01', 'avgPrice': '60000.0'}
2026-07-01 05:46:02 | INFO     | bot.orders | Order placed successfully: orderId=999 status=FILLED
```

## 4. Error Handling

The bot handles three categories of failure gracefully (prints a friendly
message, logs the details, does not crash):
- **Invalid input** — e.g. missing price on a LIMIT order, negative quantity, bad side/type
- **Binance API errors** — e.g. invalid symbol, insufficient testnet balance
- **Network failures** — e.g. timeout, connection error

## 5. Assumptions

- Only USDT-M Futures Testnet is targeted (not Spot, not Coin-M).
- `timeInForce=GTC` is used for all LIMIT orders (not exposed as a CLI flag, to keep scope small).
- Credentials are read from environment variables rather than a config file, to avoid
  ever accidentally committing a key.
- Bonus: an interactive guided CLI mode (numbered menus, input validation with
  re-prompting, and a final yes/no confirmation) is included — just run `python cli.py`
  with no flags.
- The bonus "third order type" (Stop-Limit/OCO/TWAP/Grid) was not implemented, to keep
  the core requirements solid and well-tested within the time box.

## 6. Quick Troubleshooting

| Problem | Likely Cause |
|---|---|
| `Missing API credentials` | Env vars not set in current shell session |
| `APIError(code=-2019)` | Not enough testnet margin balance — use the faucet |
| `APIError(code=-1121)` | Invalid symbol |
| Order stuck `NEW` (LIMIT) | Normal — LIMIT orders only fill when price is reached |
