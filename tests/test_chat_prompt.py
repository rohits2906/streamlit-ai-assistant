"""Tests for attaching the regular-chat system prompt."""

from types import SimpleNamespace
import unittest
from unittest.mock import patch

from agents.chat_prompt import CHAT_SYSTEM_PROMPT, WEATHER_TOOL_SCHEMA
from chatbot_memory_demo import _run_chatbot


class RunChatbotTests(unittest.TestCase):
    @patch("chatbot_memory_demo.Groq")
    def test_sends_regular_chat_system_prompt(self, groq_class) -> None:
        client = groq_class.return_value
        client.chat.completions.create.return_value.choices = [
            SimpleNamespace(message=SimpleNamespace(content="Answer"))
        ]

        answer = _run_chatbot(
            question="Hello",
            attached_logs="",
            api_key="test-key",
            model="test-model",
            history=[],
        )

        request = client.chat.completions.create.call_args.kwargs
        self.assertEqual(answer, "Answer")
        self.assertEqual(
            request["messages"][0],
            {"role": "system", "content": CHAT_SYSTEM_PROMPT},
        )
        self.assertEqual(
            request["messages"][-1],
            {"role": "user", "content": "Hello"},
        )
        self.assertEqual(
            WEATHER_TOOL_SCHEMA[0]["function"]["name"],
            "get_weather",
        )
        self.assertNotIn("tools", request)


if __name__ == "__main__":
    unittest.main()
