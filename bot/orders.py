from typing import Any, Dict, Optional
from bot.client import BinanceClient
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
    ValidationError
)
from bot.logging_config import get_bot_logger

logger = get_bot_logger("orders")

def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
    stop_price: Optional[str] = None
) -> Dict[str, Any]:
    """
    Validates arguments and places an order on Binance Futures.
    
    Args:
        client: Instantiated BinanceClient
        symbol: Trading pair (e.g., BTCUSDT)
        side: BUY or SELL
        order_type: MARKET, LIMIT, or STOP_LIMIT
        quantity: Order size in base currency
        price: Price for LIMIT or STOP_LIMIT orders
        stop_price: Trigger price for STOP_LIMIT orders
        
    Returns:
        Dict: Raw API response dictionary from Binance
    """
    # 1. Perform Input Validation
    v_symbol = validate_symbol(symbol)
    v_side = validate_side(side)
    v_type = validate_order_type(order_type)
    v_qty = validate_quantity(quantity)
    
    params = {
        "symbol": v_symbol,
        "side": v_side,
        "type": v_type,
        "quantity": v_qty
    }
    
    if v_type == "LIMIT":
        v_price = validate_price(price)
        params["price"] = v_price
        params["timeInForce"] = "GTC"
        
    elif v_type == "STOP_LIMIT":
        v_price = validate_price(price)
        v_stop = validate_stop_price(stop_price)
        params["price"] = v_price
        params["stopPrice"] = v_stop
        params["timeInForce"] = "GTC"
        
    # 2. Log Order Intent
    logger.info(
        f"Preparing to place order | Symbol: {v_symbol} | Side: {v_side} | Type: {v_type} | Qty: {v_qty}"
        + (f" | Price: {price}" if price else "")
        + (f" | StopPrice: {stop_price}" if stop_price else "")
    )
    
    # 3. Place Order via Client
    try:
        response = client.send_signed_request("POST", "/fapi/v1/order", params)
        logger.info(
            f"Successfully placed order! OrderID: {response.get('orderId')} | "
            f"Status: {response.get('status')} | ExecQty: {response.get('executedQty')}"
        )
        return response
    except Exception as e:
        logger.error(f"Failed to place order: {e}")
        raise
