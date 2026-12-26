"""Unit tests for loading the weather API key from dotenv files."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools.weather import _load_api_key


class LoadApiKeyTests(unittest.TestCase):
    def test_loads_api_key_from_env_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            env_file = Path(directory) / ".env"
            env_file.write_text(
                "OPENWEATHER_API_KEY=test-weather-key\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {}, clear=True):
                api_key = _load_api_key(env_file)

        self.assertEqual(api_key, "test-weather-key")

    def test_reports_missing_api_key(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            env_file = Path(directory) / ".env"
            env_file.write_text("", encoding="utf-8")
            with patch.dict(os.environ, {}, clear=True):
                with self.assertRaisesRegex(
                    RuntimeError, "OPENWEATHER_API_KEY was not found"
                ):
                    _load_api_key(env_file)


if __name__ == "__main__":
    unittest.main()
