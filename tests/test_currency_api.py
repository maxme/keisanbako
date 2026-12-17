"""Tests for the Frankfurter currency API request and response handling (no network)."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from Keisanbako.converters import CurrencyConverter


class TestFrankfurterRequest(unittest.TestCase):
    """The converter must call the Frankfurter v1 API with base/symbols parameters."""

    def _convert_with_response(self, body: dict) -> tuple:
        response = mock.MagicMock()
        response.read.return_value = json.dumps(body).encode()
        response.__enter__.return_value = response
        with tempfile.TemporaryDirectory() as tmp:
            cache_file = Path(tmp) / "cache.json"
            with mock.patch.object(CurrencyConverter, "CACHE_FILE", cache_file), mock.patch(
                "Keisanbako.converters.urllib.request.urlopen", return_value=response
            ) as urlopen:
                result = CurrencyConverter.convert(750000, "JPY", "EUR")
        return result, urlopen.call_args[0][0].full_url

    def test_request_uses_v1_endpoint(self):
        """The old api.frankfurter.app host now redirects; requests must go to the v1 endpoint."""
        _, url = self._convert_with_response({"amount": 750000.0, "base": "JPY", "rates": {"EUR": 4324.76}})
        self.assertTrue(url.startswith("https://api.frankfurter.dev/v1/latest?"), url)

    def test_request_uses_base_and_symbols_parameters(self):
        """v1 expects base/symbols instead of from/to."""
        _, url = self._convert_with_response({"amount": 750000.0, "base": "JPY", "rates": {"EUR": 4324.76}})
        self.assertIn("base=JPY", url)
        self.assertIn("symbols=EUR", url)
        self.assertNotIn("from=", url)
        self.assertNotIn("to=", url)

    def test_parses_converted_amount_from_rates(self):
        """The converted total is read from rates[to], as returned when amount is sent."""
        result, _ = self._convert_with_response({"amount": 750000.0, "base": "JPY", "rates": {"EUR": 4324.76}})
        self.assertEqual(result, (4324.76, "EUR"))


if __name__ == "__main__":
    unittest.main()
