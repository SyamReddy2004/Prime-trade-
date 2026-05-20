import re

class ValidationError(Exception):
    """Exception raised for input validation errors."""
    pass

def validate_symbol(symbol: str) -> str:
    """
    Validates the trading symbol (e.g., BTCUSDT).
    Must be alphanumeric, uppercase, and between 3 and 12 characters.
    """
    if not symbol:
        raise ValidationError("Symbol cannot be empty.")
    
    cleaned = symbol.strip().upper()
    
    # Binance symbols are alphanumeric (letters and numbers)
    # E.g., BTCUSDT, 1000LUNCUSDT, 1000SHIBUSDT
    if not re.match(r'^[A-Z0-9]{3,15}$', cleaned):
        raise ValidationError(f"Invalid symbol format: '{symbol}'. Must be alphanumeric and 3-15 characters long.")
    
    return cleaned

def validate_side(side: str) -> str:
    """
    Validates the order side. Must be BUY or SELL.
    """
    if not side:
        raise ValidationError("Order side cannot be empty.")
    
    cleaned = side.strip().upper()
    if cleaned not in ('BUY', 'SELL'):
        raise ValidationError(f"Invalid order side: '{side}'. Must be 'BUY' or 'SELL'.")
    
    return cleaned

def validate_order_type(order_type: str) -> str:
    """
    Validates the order type. Must be MARKET, LIMIT, or STOP_LIMIT.
    """
    if not order_type:
        raise ValidationError("Order type cannot be empty.")
    
    cleaned = order_type.strip().upper()
    if cleaned not in ('MARKET', 'LIMIT', 'STOP_LIMIT'):
        raise ValidationError(f"Invalid order type: '{order_type}'. Must be 'MARKET', 'LIMIT', or 'STOP_LIMIT'.")
    
    return cleaned

def validate_quantity(quantity: str) -> float:
    """
    Validates order quantity. Must be a positive float.
    """
    if not quantity:
        raise ValidationError("Quantity cannot be empty.")
    
    try:
        val = float(quantity)
    except ValueError:
        raise ValidationError(f"Invalid quantity: '{quantity}'. Must be a number.")
    
    if val <= 0:
        raise ValidationError("Quantity must be greater than zero.")
    
    return val

def validate_price(price: str) -> float:
    """
    Validates order price. Must be a positive float.
    """
    if not price:
        raise ValidationError("Price cannot be empty for LIMIT or STOP_LIMIT orders.")
    
    try:
        val = float(price)
    except ValueError:
        raise ValidationError(f"Invalid price: '{price}'. Must be a number.")
    
    if val <= 0:
        raise ValidationError("Price must be greater than zero.")
    
    return val

def validate_stop_price(stop_price: str) -> float:
    """
    Validates stop price. Must be a positive float.
    """
    if not stop_price:
        raise ValidationError("Stop Price cannot be empty for STOP_LIMIT orders.")
    
    try:
        val = float(stop_price)
    except ValueError:
        raise ValidationError(f"Invalid stop price: '{stop_price}'. Must be a number.")
    
    if val <= 0:
        raise ValidationError("Stop Price must be greater than zero.")
    
    return val
