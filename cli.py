import sys
import os
import argparse
from typing import Optional
from dotenv import load_dotenv

# Questionary and Rich for CLI UX
import questionary
from questionary import Validator, ValidationError as QValidationError
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

# Bot imports
from bot.logging_config import setup_logging, get_bot_logger
from bot.client import BinanceClient, BinanceError
from bot.orders import place_order
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
    ValidationError
)

# Load environment variables from .env
load_dotenv()

logger = get_bot_logger("cli")
console = Console()

# --- Questionary Custom Validators ---
class SymbolPromptValidator(Validator):
    def validate(self, document):
        try:
            validate_symbol(document.text)
        except ValidationError as e:
            raise QValidationError(message=str(e), cursor_position=len(document.text))

class QuantityPromptValidator(Validator):
    def validate(self, document):
        try:
            validate_quantity(document.text)
        except ValidationError as e:
            raise QValidationError(message=str(e), cursor_position=len(document.text))

class PricePromptValidator(Validator):
    def validate(self, document):
        try:
            validate_price(document.text)
        except ValidationError as e:
            raise QValidationError(message=str(e), cursor_position=len(document.text))

class StopPricePromptValidator(Validator):
    def validate(self, document):
        try:
            validate_stop_price(document.text)
        except ValidationError as e:
            raise QValidationError(message=str(e), cursor_position=len(document.text))


def print_title():
    """Prints a beautiful CLI title panel."""
    console.print(
        Panel.fit(
            "[bold cyan]⚡ Binance Futures Trading Bot (USDT-M) ⚡[/bold cyan]\n"
            "[dim]Simplified execution console for testnet orders[/dim]",
            border_style="cyan"
        )
    )

def run_interactive_mode() -> tuple:
    """
    Launches step-by-step interactive CLI questions with live validation.
    """
    print_title()
    
    symbol = questionary.text(
        "Enter symbol (e.g., BTCUSDT):",
        default="BTCUSDT",
        validate=SymbolPromptValidator
    ).ask()
    
    if symbol is None:  # User cancelled via Ctrl+C
        sys.exit(0)

    side = questionary.select(
        "Select Side:",
        choices=["BUY", "SELL"]
    ).ask()
    
    if side is None:
        sys.exit(0)

    order_type = questionary.select(
        "Select Order Type:",
        choices=["MARKET", "LIMIT", "STOP_LIMIT"]
    ).ask()
    
    if order_type is None:
        sys.exit(0)

    quantity = questionary.text(
        "Enter quantity:",
        default="0.001",
        validate=QuantityPromptValidator
    ).ask()
    
    if quantity is None:
        sys.exit(0)

    price = None
    if order_type in ("LIMIT", "STOP_LIMIT"):
        price = questionary.text(
            "Enter price:",
            validate=PricePromptValidator
        ).ask()
        if price is None:
            sys.exit(0)

    stop_price = None
    if order_type == "STOP_LIMIT":
        stop_price = questionary.text(
            "Enter stop trigger price:",
            validate=StopPricePromptValidator
        ).ask()
        if stop_price is None:
            sys.exit(0)

    return symbol, side, order_type, quantity, price, stop_price


def display_order_summary(request_data: dict, response_data: dict, is_mock: bool):
    """
    Renders a stunning Rich Table showing both request values and server execution details.
    """
    # Create Table
    table = Table(title="Order Execution Summary", border_style="cyan", show_lines=True)
    table.add_column("Property", style="bold yellow")
    table.add_column("Value", style="white")
    
    # Request fields
    table.add_row("Execution Mode", "[bold green]LIVE (Testnet)[/bold green]" if not is_mock else "[bold yellow]DRY-RUN (Mock Mode)[/bold yellow]")
    table.add_row("Trading Symbol", request_data["symbol"])
    table.add_row("Side", f"[bold green]BUY[/bold green]" if request_data["side"] == "BUY" else f"[bold red]SELL[/bold red]")
    table.add_row("Order Type", request_data["type"])
    table.add_row("Requested Qty", request_data["quantity"])
    
    if "price" in request_data:
        table.add_row("Limit Price", str(request_data["price"]))
    if "stopPrice" in request_data:
        table.add_row("Stop Trigger Price", str(request_data["stopPrice"]))
        
    # Divider for response details
    table.add_section()
    
    # Response fields
    table.add_row("Order ID", str(response_data.get("orderId", "N/A")))
    
    # Status coloring
    status = response_data.get("status", "UNKNOWN")
    if status == "FILLED":
        status_str = f"[bold green]{status}[/bold green]"
    elif status == "NEW":
        status_str = f"[bold blue]{status}[/bold blue]"
    else:
        status_str = f"[bold yellow]{status}[/bold yellow]"
        
    table.add_row("Execution Status", status_str)
    table.add_row("Executed Qty", str(response_data.get("executedQty", "0.0")))
    
    # Average Price (often avgPrice in futures, fallback to price or N/A)
    avg_price = response_data.get("avgPrice", "0.0")
    if avg_price == "0.0" or not avg_price:
        avg_price = response_data.get("price", "N/A")
    table.add_row("Average Exec Price", str(avg_price))
    
    console.print("\n")
    console.print(table)
    
    # Final Result banner
    console.print(
        Panel.fit(
            f"[bold green]✔ Success![/bold green] Order placed successfully with status {status_str}.",
            border_style="green"
        )
    )
    console.print("\n")


def main():
    parser = argparse.ArgumentParser(description="Binance Futures Testnet (USDT-M) Trading Bot")
    parser.add_argument("--symbol", type=str, help="Trading symbol (e.g. BTCUSDT)")
    parser.add_argument("--side", type=str, choices=["BUY", "SELL"], help="BUY or SELL")
    parser.add_argument("--type", type=str, choices=["MARKET", "LIMIT", "STOP_LIMIT"], help="MARKET, LIMIT, or STOP_LIMIT")
    parser.add_argument("--quantity", type=str, help="Quantity to trade")
    parser.add_argument("--price", type=str, help="Limit price (required for LIMIT / STOP_LIMIT)")
    parser.add_argument("--stop-price", type=str, dest="stop_price", help="Trigger stop price (required for STOP_LIMIT)")
    parser.add_argument("--interactive", "-i", action="store_true", help="Launch interactive UI mode")
    
    args = parser.parse_args()
    
    # Setup values. Check if we need interactive mode
    is_interactive = args.interactive or not any([args.symbol, args.side, args.type, args.quantity])
    
    if is_interactive:
        # Interactive mode: Suppress logging to stdout to keep UI clean, but write to log file
        setup_logging(console_output=False)
        symbol, side, order_type, quantity, price, stop_price = run_interactive_mode()
    else:
        # Direct CLI args: Keep standard logging visible to stdout
        setup_logging(console_output=True)
        symbol, side, order_type, quantity, price, stop_price = (
            args.symbol,
            args.side,
            args.type,
            args.quantity,
            args.price,
            args.stop_price
        )
        
    # Read API credentials
    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")
    
    # Initialize client (uses dry-run mock mode automatically if keys are missing)
    client = BinanceClient(
        api_key=api_key,
        api_secret=api_secret,
        base_url="https://testnet.binancefuture.com"
    )
    
    # Format and present input summaries to console
    request_summary = {
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "quantity": quantity
    }
    if price:
        request_summary["price"] = price
    if stop_price:
        request_summary["stopPrice"] = stop_price
        
    if not is_interactive:
        console.print(f"[bold cyan]Order Request Summary:[/bold cyan] {request_summary}")
        
    try:
        # Place the order
        response = place_order(
            client=client,
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price
        )
        
        # Display execution details
        display_order_summary(request_summary, response, client.is_mock)
        
    except ValidationError as e:
        console.print(Panel(f"[bold red]Validation Error:[/bold red] {e}", border_style="red"))
        sys.exit(1)
    except BinanceError as e:
        console.print(Panel(f"[bold red]Binance Execution Error:[/bold red] {e}", border_style="red"))
        sys.exit(2)
    except Exception as e:
        console.print(Panel(f"[bold red]Unexpected Error:[/bold red] {e}", border_style="red"))
        sys.exit(3)

if __name__ == "__main__":
    main()
