"""Unit tests for the prompt-driven coding agent."""

from types import SimpleNamespace
import unittest
from unittest.mock import patch

from agents.coding_agent import CODING_AGENT_PROMPT, run_coding_agent


class RunCodingAgentTests(unittest.TestCase):
    @patch("agents.coding_agent.Groq")
    def test_sends_prompt_and_context(self, groq_class) -> None:
        client = groq_class.return_value
        client.chat.completions.create.return_value.choices = [
            SimpleNamespace(
                message=SimpleNamespace(content="Suggested solution")
            )
        ]

        answer = run_coding_agent(
            user_request="Add a parser",
            api_key="test-key",
            model="openai/gpt-oss-120b",
            attached_context="def parse_line(value): ...",
        )

        request = client.chat.completions.create.call_args.kwargs
        self.assertEqual(answer, "Suggested solution")
        self.assertEqual(
            request["messages"][0]["content"], CODING_AGENT_PROMPT
        )
        self.assertIn("Add a parser", request["messages"][1]["content"])
        self.assertIn(
            "def parse_line(value): ...", request["messages"][1]["content"]
        )
        self.assertEqual(request["reasoning_effort"], "low")

    @patch("agents.coding_agent.Groq")
    def test_rejects_empty_request_without_groq_call(self, groq_class) -> None:
        with self.assertRaisesRegex(ValueError, "request cannot be empty"):
            run_coding_agent(
                user_request=" ",
                api_key="test-key",
                model="openai/gpt-oss-120b",
            )

        groq_class.assert_not_called()


if __name__ == "__main__":
    unittest.main()
