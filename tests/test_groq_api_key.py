"""Tests for loading the Groq API key from deployment secrets."""

import os
import unittest
from unittest.mock import patch

import chatbot_memory_demo


class GroqApiKeyTests(unittest.TestCase):
    def test_reads_streamlit_secret_when_environment_key_is_missing(self) -> None:
        with (
            patch.dict(os.environ, {}, clear=True),
            patch.object(
                chatbot_memory_demo.st,
                "secrets",
                {"GROQ_API_KEY": "streamlit-secret"},
                create=True,
            ),
        ):
            api_key = chatbot_memory_demo._get_groq_api_key()

        self.assertEqual(api_key, "streamlit-secret")

    def test_environment_key_takes_precedence(self) -> None:
        with (
            patch.dict(os.environ, {"GROQ_API_KEY": "environment-key"}, clear=True),
            patch.object(
                chatbot_memory_demo.st,
                "secrets",
                {"GROQ_API_KEY": "streamlit-secret"},
                create=True,
            ),
        ):
            api_key = chatbot_memory_demo._get_groq_api_key()

        self.assertEqual(api_key, "environment-key")


if __name__ == "__main__":
    unittest.main()
