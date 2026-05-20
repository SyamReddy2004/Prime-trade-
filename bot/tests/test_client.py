import unittest
from unittest.mock import patch, MagicMock
import time
import requests
from bot.client import BinanceClient, BinanceAPIError, BinanceNetworkError

class TestBinanceClient(unittest.TestCase):

    def test_mock_mode_fallback_when_keys_missing(self):
        # Client initialized with no keys should default to mock mode
        client = BinanceClient()
        self.assertTrue(client.is_mock)
        
        client_with_keys = BinanceClient(api_key="key", api_secret="secret")
        self.assertFalse(client_with_keys.is_mock)

    def test_mock_time_sync(self):
        client = BinanceClient(is_mock=True)
        offset = client.sync_time()
        self.assertEqual(offset, 0)
        self.assertEqual(client.time_offset, 0)

    def test_mock_order_market(self):
        client = BinanceClient(is_mock=True)
        params = {
            "symbol": "BTCUSDT",
            "side": "BUY",
            "type": "MARKET",
            "quantity": "0.01"
        }
        res = client.send_signed_request("POST", "/fapi/v1/order", params)
        self.assertEqual(res["symbol"], "BTCUSDT")
        self.assertEqual(res["side"], "BUY")
        self.assertEqual(res["type"], "MARKET")
        self.assertEqual(res["executedQty"], "0.01")
        self.assertEqual(res["status"], "FILLED")
        self.assertEqual(res["price"], "0.0")  # Market orders specify 0.0 price
        self.assertEqual(res["avgPrice"], "62500.0")

    def test_mock_order_limit(self):
        client = BinanceClient(is_mock=True)
        params = {
            "symbol": "ETHUSDT",
            "side": "SELL",
            "type": "LIMIT",
            "quantity": "2.5",
            "price": "3150.0",
            "timeInForce": "GTC"
        }
        res = client.send_signed_request("POST", "/fapi/v1/order", params)
        self.assertEqual(res["symbol"], "ETHUSDT")
        self.assertEqual(res["side"], "SELL")
        self.assertEqual(res["type"], "LIMIT")
        self.assertEqual(res["executedQty"], "0.0")
        self.assertEqual(res["status"], "NEW")
        self.assertEqual(res["price"], "3150.0")

    @patch("bot.client.requests.post")
    def test_signed_request_headers_and_signature(self, mock_post):
        # Configure the mock response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"orderId": 99999}
        mock_response.text = '{"orderId": 99999}'
        mock_post.return_value = mock_response

        # Instantiate live client
        client = BinanceClient(api_key="my_key", api_secret="my_secret")
        client.time_offset = 100  # Set offset manually to avoid sync time call
        
        params = {"symbol": "BTCUSDT", "side": "BUY", "type": "MARKET", "quantity": "0.05"}
        res = client.send_signed_request("POST", "/fapi/v1/order", params)
        
        # Verify result and call parameters
        self.assertEqual(res["orderId"], 99999)
        mock_post.assert_called_once()
        
        # Extract args sent to requests.post
        args, kwargs = mock_post.call_args
        url = args[0]
        data_sent = kwargs["data"]
        headers_sent = kwargs["headers"]
        
        self.assertEqual(headers_sent["X-MBX-APIKEY"], "my_key")
        self.assertIn("symbol=BTCUSDT", data_sent)
        self.assertIn("signature=", data_sent)
        self.assertIn("timestamp=", data_sent)

    @patch("bot.client.requests.post")
    def test_signed_request_api_error(self, mock_post):
        # Configure mock response for error
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_response.json.return_value = {"code": -1102, "msg": "Mandatory parameter 'signature' was not sent."}
        mock_response.text = '{"code": -1102, "msg": "Mandatory parameter \'signature\' was not sent."}'
        mock_post.return_value = mock_response

        client = BinanceClient(api_key="my_key", api_secret="my_secret")
        client.time_offset = 0

        with self.assertRaises(BinanceAPIError) as context:
            client.send_signed_request("POST", "/fapi/v1/order", {"symbol": "BTCUSDT"})
            
        self.assertEqual(context.exception.code, -1102)
        self.assertIn("Mandatory parameter", context.exception.message)

    @patch("bot.client.requests.post")
    def test_signed_request_network_error(self, mock_post):
        mock_post.side_effect = requests.exceptions.Timeout("Connection timed out")

        client = BinanceClient(api_key="my_key", api_secret="my_secret")
        client.time_offset = 0

        with self.assertRaises(BinanceNetworkError):
            client.send_signed_request("POST", "/fapi/v1/order", {"symbol": "BTCUSDT"})

if __name__ == "__main__":
    unittest.main()
