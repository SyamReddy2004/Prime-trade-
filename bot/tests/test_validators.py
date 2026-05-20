import unittest
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
    ValidationError
)

class TestValidators(unittest.TestCase):
    
    def test_validate_symbol_valid(self):
        self.assertEqual(validate_symbol("BTCUSDT"), "BTCUSDT")
        self.assertEqual(validate_symbol("ethusdt"), "ETHUSDT")
        self.assertEqual(validate_symbol(" 1000shibusdt "), "1000SHIBUSDT")
        
    def test_validate_symbol_invalid(self):
        with self.assertRaises(ValidationError):
            validate_symbol("")
        with self.assertRaises(ValidationError):
            validate_symbol("AB")  # Too short
        with self.assertRaises(ValidationError):
            validate_symbol("BTC-USDT")  # Special characters not allowed
        with self.assertRaises(ValidationError):
            validate_symbol("A" * 20)  # Too long

    def test_validate_side_valid(self):
        self.assertEqual(validate_side("BUY"), "BUY")
        self.assertEqual(validate_side("sell"), "SELL")
        self.assertEqual(validate_side(" buy "), "BUY")

    def test_validate_side_invalid(self):
        with self.assertRaises(ValidationError):
            validate_side("HOLD")
        with self.assertRaises(ValidationError):
            validate_side("")

    def test_validate_order_type_valid(self):
        self.assertEqual(validate_order_type("MARKET"), "MARKET")
        self.assertEqual(validate_order_type("limit"), "LIMIT")
        self.assertEqual(validate_order_type("stop_limit"), "STOP_LIMIT")

    def test_validate_order_type_invalid(self):
        with self.assertRaises(ValidationError):
            validate_order_type("STOP")
        with self.assertRaises(ValidationError):
            validate_order_type("")

    def test_validate_quantity_valid(self):
        self.assertEqual(validate_quantity("0.001"), 0.001)
        self.assertEqual(validate_quantity(1.5), 1.5)
        
    def test_validate_quantity_invalid(self):
        with self.assertRaises(ValidationError):
            validate_quantity("-0.001")
        with self.assertRaises(ValidationError):
            validate_quantity("0")
        with self.assertRaises(ValidationError):
            validate_quantity("abc")
        with self.assertRaises(ValidationError):
            validate_quantity("")

    def test_validate_price_valid(self):
        self.assertEqual(validate_price("62000.5"), 62000.5)
        self.assertEqual(validate_price(100), 100.0)

    def test_validate_price_invalid(self):
        with self.assertRaises(ValidationError):
            validate_price("-1")
        with self.assertRaises(ValidationError):
            validate_price("0")
        with self.assertRaises(ValidationError):
            validate_price("xyz")
        with self.assertRaises(ValidationError):
            validate_price("")

    def test_validate_stop_price_valid(self):
        self.assertEqual(validate_stop_price("61800"), 61800.0)

    def test_validate_stop_price_invalid(self):
        with self.assertRaises(ValidationError):
            validate_stop_price("0")
        with self.assertRaises(ValidationError):
            validate_stop_price("")

if __name__ == "__main__":
    unittest.main()
