# Simplified Binance Futures Trading Bot (USDT-M)

A robust, structured Python command-line utility to place `MARKET`, `LIMIT`, and `STOP_LIMIT` orders on the Binance Futures Testnet (USDT-M). 

This application provides a highly polished visual interface, automatic client time synchronization with the Binance server, input validation, and a mock/dry-run mode fallback that lets you test features without setting up live API keys.

---

## Features
- **Supported Order Types**: `MARKET`, `LIMIT`, and `STOP_LIMIT` (Bonus Feature).
- **Interactive Mode**: Launch a beautiful step-by-step interactive command-line interface with real-time field validation if executed without arguments.
- **Clock Drift Correction**: Synchronizes client time automatically with the Binance server clock to prevent timestamp window errors (`recvWindow`).
- **Dry-Run / Mock Fallback**: Automatically activates a simulated trading engine if API credentials are not set, generating realistic responses for easy local evaluation.
- **Audit Logging**: Logs detailed request queries, status codes, server responses, and exceptions to a persistent `trading_bot.log` file.
- **Visual Console**: Uses the `rich` library to print neat summary tables and colorized transaction banners.

---

## Project Structure
```text
trading_bot/
  bot/
    __init__.py
    client.py          # Binance REST client with signing & time sync
    logging_config.py  # Formatter & log-handler setups (file/stdout)
    orders.py          # Higher-level order orchestration & parsing
    validators.py      # Field rules (symbol, quantity, price formats)
    tests/             # Unit tests for client & validation modules
      __init__.py
      test_client.py
      test_validators.py
  cli.py               # Main CLI parsing & interactive UI prompts
  requirements.txt     # Library dependencies
  .gitignore           # Keeps credentials & logs out of git
  README.md            # Documentation
  trading_bot.log      # Persistent log file (generated after runs)
```

---

## Setup Instructions

### 1. Prerequisite
Ensure you have **Python 3.8+** installed on your system.

### 2. Clone and Setup Environment
Navigate to the project root directory and set up the virtual environment:
```bash
# Create a virtual environment
python3 -m venv venv

# Activate it (Mac/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. API Credentials (Optional)
If you want to run live trades on the Binance Futures Testnet:
1. Log in to your [Binance Futures Testnet](https://testnet.binancefuture.com) account.
2. Generate API credentials.
3. Create a `.env` file in the root directory containing your keys:
   ```env
   BINANCE_API_KEY=your_actual_testnet_api_key
   BINANCE_API_SECRET=your_actual_testnet_api_secret
   ```

*Note: If no `.env` file is present, the bot defaults to **Dry-Run (Mock Mode)**, printing and logging mock server execution outputs.*

---

## Execution Examples

### Mode A: Interactive Console (Recommended)
Simply run the script with no arguments. The bot launches a guided setup menu with input checking:
```bash
python cli.py
```
Or force it using the `-i` flag:
```bash
python cli.py -i
```

### Mode B: Direct CLI Arguments
Place orders directly using shell command parameters:

#### 1. Place a MARKET Order
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.05
```

#### 2. Place a LIMIT Order
```bash
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 2.0 --price 3150.5
```

#### 3. Place a STOP_LIMIT Order (Bonus)
```bash
python cli.py --symbol SOLUSDT --side BUY --type STOP_LIMIT --quantity 10.0 --price 155.0 --stop-price 150.0
```

---

## Running Unit Tests
A comprehensive suite of unit tests validates signature creation, clock offsetting, API exceptions, and validator logic. Execute them with:
```bash
python -m unittest discover -s bot/tests
```

---

## Logging Details
All requests and execution logs are output to **`trading_bot.log`**.
- It records timestamps, request URLs, parameter payloads, HTTP statuses, and full JSON responses.
- In **Interactive Mode**, stdout logging is suppressed to keep the menu interface clean, but everything is still appended to the log file.
- In **Direct CLI Mode**, logs are mirrored to the stdout console for immediate feedback.
