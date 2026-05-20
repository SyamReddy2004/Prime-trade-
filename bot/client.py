import hmac
import hashlib
import time
import urllib.parse
import requests
from typing import Any, Dict, Optional
from bot.logging_config import get_bot_logger

class BinanceError(Exception):
    """Base exception for Binance Client errors."""
    pass

class BinanceAPIError(BinanceError):
    """Exception raised for error responses from the Binance API."""
    def __init__(self, message: str, code: int, status_code: int):
        self.message = message
        self.code = code
        self.status_code = status_code
        super().__init__(f"Binance API Error (code={code}, status={status_code}): {message}")

class BinanceNetworkError(BinanceError):
    """Exception raised for network connectivity issues."""
    def __init__(self, message: str, original_exception: Exception):
        self.message = message
        self.original_exception = original_exception
        super().__init__(f"Network Connection Error: {message}")

class BinanceClient:
    """
    Binance Futures REST API (USDT-M) Client.
    Supports real execution and mock/dry-run execution.
    """
    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        base_url: str = "https://testnet.binancefuture.com",
        is_mock: bool = False
    ):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.is_mock = is_mock or not (api_key and api_secret)
        self.logger = get_bot_logger("BinanceClient")
        self.time_offset: Optional[int] = None
        
        if self.is_mock:
            self.logger.info("Initializing client in MOCK/DRY-RUN mode.")
        else:
            self.logger.info(f"Initializing client in LIVE mode using base URL: {self.base_url}")
            
    def sync_time(self) -> int:
        """
        Synchronizes the client clock with Binance server clock.
        Calculates time offset (serverTime - localTime).
        Returns the offset in milliseconds.
        """
        if self.is_mock:
            self.time_offset = 0
            return 0
            
        self.logger.debug("Synchronizing client clock with Binance server time...")
        local_time_before = int(time.time() * 1000)
        try:
            # We call the public time endpoint
            server_time_data = self.send_public_request("GET", "/fapi/v1/time")
            server_time = server_time_data["serverTime"]
            local_time_after = int(time.time() * 1000)
            
            # Simple round-trip time approximation
            rtt = (local_time_after - local_time_before) // 2
            local_time = local_time_before + rtt
            
            self.time_offset = server_time - local_time
            self.logger.info(f"Clock synced. Server offset: {self.time_offset} ms (RTT: {rtt * 2} ms)")
            return self.time_offset
        except BinanceError as e:
            self.logger.error(f"Failed to sync time: {e}. Falling back to 0 offset.")
            self.time_offset = 0
            return 0

    def send_public_request(self, method: str, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Sends an unsigned public request to the API.
        """
        if self.is_mock:
            return self._handle_mock_request(method, endpoint, params)
            
        url = f"{self.base_url}{endpoint}"
        if params:
            query_string = urllib.parse.urlencode(params)
            url = f"{url}?{query_string}"
            
        self.logger.debug(f"Sending public request: {method} {url}")
        
        try:
            response = requests.request(method, url, timeout=10)
            self.logger.debug(f"Received response status: {response.status_code}")
            
            if response.status_code != 200:
                try:
                    err_json = response.json()
                    raise BinanceAPIError(err_json.get("msg", "API Error"), err_json.get("code", 0), response.status_code)
                except ValueError:
                    raise BinanceAPIError(f"HTTP {response.status_code}: {response.text}", 0, response.status_code)
                    
            return response.json()
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Network error in public request: {e}")
            raise BinanceNetworkError(f"Network error: {e}", e)

    def send_signed_request(self, method: str, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Sends an HMAC-SHA256 signed request to the API.
        Parameters are serialized as application/x-www-form-urlencoded in the POST request body.
        """
        if self.is_mock:
            return self._handle_mock_request(method, endpoint, params)
            
        if not self.api_key or not self.api_secret:
            raise ValueError("API Key and Secret are required for signed requests.")
            
        if self.time_offset is None:
            self.sync_time()
            
        payload = params.copy() if params else {}
        payload["timestamp"] = int(time.time() * 1000) + self.time_offset
        
        # Serialize the query string
        query_string = urllib.parse.urlencode(payload)
        
        # Generate HMAC signature
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()
        
        # Construct final request parameters
        # Signature is ALWAYS the last parameter
        data = f"{query_string}&signature={signature}"
        url = f"{self.base_url}{endpoint}"
        headers = {
            "X-MBX-APIKEY": self.api_key,
            "Content-Type": "application/x-www-form-urlencoded"
        }
        
        self.logger.debug(f"Sending signed request: {method} {url}")
        self.logger.debug(f"Request payload: {data}")
        
        try:
            if method.upper() == "POST":
                response = requests.post(url, data=data, headers=headers, timeout=10)
            elif method.upper() == "GET":
                response = requests.get(f"{url}?{data}", headers=headers, timeout=10)
            elif method.upper() == "DELETE":
                response = requests.delete(f"{url}?{data}", headers=headers, timeout=10)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
                
            self.logger.debug(f"Received response status: {response.status_code}")
            
            # Log response content for auditing/debugging
            self.logger.info(f"API Response ({response.status_code}): {response.text}")
            
            if response.status_code != 200:
                try:
                    err_json = response.json()
                    raise BinanceAPIError(err_json.get("msg", "API Error"), err_json.get("code", 0), response.status_code)
                except ValueError:
                    raise BinanceAPIError(f"HTTP {response.status_code}: {response.text}", 0, response.status_code)
                    
            return response.json()
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Network error in signed request: {e}")
            raise BinanceNetworkError(f"Network error: {e}", e)

    def _handle_mock_request(self, method: str, endpoint: str, params: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Simulates the responses of the Binance Futures API for testing/dry-run purposes.
        """
        self.logger.info(f"[MOCK REQUEST] {method} {endpoint} | Params: {params}")
        
        if endpoint == "/fapi/v1/time":
            return {"serverTime": int(time.time() * 1000)}
            
        if endpoint == "/fapi/v1/order":
            if method.upper() == "POST":
                # Simulated order processing
                symbol = params.get("symbol", "BTCUSDT")
                side = params.get("side", "BUY")
                order_type = params.get("type", "MARKET")
                quantity = params.get("quantity", "0.0")
                price = params.get("price", "0.0")
                time_in_force = params.get("timeInForce", "GTC")
                stop_price = params.get("stopPrice", None)
                
                order_id = int(time.time() * 100) % 1000000000
                
                # Mock average price based on symbol
                mock_prices = {
                    "BTCUSDT": 62500.0,
                    "ETHUSDT": 3100.0,
                    "BNBUSDT": 580.0,
                    "SOLUSDT": 150.0
                }
                base_price = mock_prices.get(symbol, 100.0)
                
                if order_type == "MARKET":
                    avg_price = str(base_price)
                    executed_qty = quantity
                    status = "FILLED"
                elif order_type == "LIMIT":
                    avg_price = "0.0"
                    executed_qty = "0.0"
                    status = "NEW"
                elif order_type == "STOP_LIMIT":
                    avg_price = "0.0"
                    executed_qty = "0.0"
                    status = "NEW"
                else:
                    status = "NEW"
                    avg_price = "0.0"
                    executed_qty = "0.0"
                
                resp = {
                    "orderId": order_id,
                    "symbol": symbol,
                    "status": status,
                    "clientOrderId": f"mock_{order_id}",
                    "price": str(price),
                    "avgPrice": avg_price,
                    "origQty": str(quantity),
                    "executedQty": str(executed_qty),
                    "cumQty": str(executed_qty),
                    "cumQuote": str(float(executed_qty) * float(avg_price)) if order_type == "MARKET" else "0.0",
                    "timeInForce": time_in_force,
                    "type": order_type,
                    "reduceOnly": params.get("reduceOnly", False),
                    "side": side,
                    "positionSide": params.get("positionSide", "BOTH"),
                    "stopPrice": str(stop_price) if stop_price else "0.0",
                    "workingType": "CONTRACT_PRICE",
                    "priceProtect": False,
                    "origType": order_type,
                    "updateTime": int(time.time() * 1000)
                }
                self.logger.info(f"[MOCK RESPONSE] {resp}")
                return resp
                
        # Fallback empty JSON response
        return {}
