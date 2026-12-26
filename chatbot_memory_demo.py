"""A single chat interface for teaching prompt agents, tools, and skills."""

import json
import os
import re
import time
import uuid

import streamlit as st
from dotenv import load_dotenv
from groq import Groq, GroqError
from streamlit.runtime.uploaded_file_manager import UploadedFile

from agents.chat_prompt import CHAT_SYSTEM_PROMPT, WEATHER_TOOL_SCHEMA
from agents.coding_agent import run_coding_agent
from agents.log_analysis_agent import run_log_analysis
# WEATHER TOOL IMPLEMENTATION: Python calls this after Groq selects the tool.
from tools.weather import get_weather


load_dotenv()

DEFAULT_MODEL = "openai/gpt-oss-120b"
AGENT_MENTION_PATTERN = re.compile(
    r"@(log-analyst|coding-agent)\b", re.IGNORECASE
)
MAX_LOG_CHARS = 100_000
MAX_WEATHER_TOOL_ROUNDS = 3


def _get_groq_api_key() -> str:
    api_key = os.environ.get("GROQ_API_KEY", "")
    if api_key:
        return api_key
    try:
        return st.secrets.get("GROQ_API_KEY", "")
    except FileNotFoundError:
        return ""


def _new_conversation() -> str:
    conversation_id = uuid.uuid4().hex
    st.session_state["conversations"][conversation_id] = {
        "title": "New chat",
        "updated_at": time.time_ns(),
        "messages": [],
    }
    st.session_state["active_conversation_id"] = conversation_id
    return conversation_id


def _conversation_title(question: str, filenames: list[str]) -> str:
    title = AGENT_MENTION_PATTERN.sub("", question).strip()
    if not title and filenames:
        title = filenames[0]
    if not title:
        title = "New chat"
    title = " ".join(title.split())
    return title if len(title) <= 38 else title[:35].rstrip() + "..."


def _initialize_conversations() -> None:
    if "conversations" not in st.session_state:
        previous_history = st.session_state.pop("chat_history", [])
        st.session_state["conversations"] = {}
    else:
        previous_history = []

    if previous_history:
        conversation_id = uuid.uuid4().hex
        first_user_message = next(
            (message["content"] for message in previous_history if message["role"] == "user"),
            "",
        )
        st.session_state["conversations"][conversation_id] = {
            "title": _conversation_title(first_user_message, []),
            "updated_at": time.time_ns(),
            "messages": previous_history,
        }
        st.session_state["active_conversation_id"] = conversation_id
    elif not st.session_state["conversations"]:
        _new_conversation()
    elif st.session_state.get("active_conversation_id") not in st.session_state["conversations"]:
        latest_id = max(
            st.session_state["conversations"],
            key=lambda key: st.session_state["conversations"][key]["updated_at"],
        )
        st.session_state["active_conversation_id"] = latest_id


def _read_chat_files(files: list[UploadedFile]) -> tuple[str, list[str], bool]:
    file_contents = []
    filenames = []
    for uploaded_file in files:
        filename = uploaded_file.name
        content = uploaded_file.getvalue().decode("utf-8-sig")
        filenames.append(filename)
        file_contents.append("### {}\n{}".format(filename, content))

    combined = "\n\n".join(file_contents)
    truncated = len(combined) > MAX_LOG_CHARS
    if truncated:
        combined = combined[:MAX_LOG_CHARS]
        combined += "\n\n[Input truncated for this classroom demo.]"
    return combined, filenames, truncated


def _run_chatbot(
    question: str,
    attached_logs: str,
    api_key: str,
    model: str,
    history: list[dict[str, object]],
) -> str:
    messages = [
        {"role": "system", "content": CHAT_SYSTEM_PROMPT},
        *[
            {"role": message["role"], "content": message["content"]}
            for message in history
        ],
    ]
    user_content = question
    if attached_logs:
        user_content += "\n\nAttached log file contents:\n{}".format(attached_logs)
    messages.append({"role": "user", "content": user_content})
    client = Groq(api_key=api_key)

    for _ in range(MAX_WEATHER_TOOL_ROUNDS):
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            max_completion_tokens=1200,
            # Uncomment to register the weather tool with Groq.
            # tools=WEATHER_TOOL_SCHEMA,
            # tool_choice="auto",
            **(
                {"reasoning_effort": "low"}
                if model.startswith("openai/gpt-oss")
                else {}
            ),
        )
        message = response.choices[0].message
        tool_calls = getattr(message, "tool_calls", None) or []
        if not tool_calls:
            return message.content or ""

        # Groq requested a tool; Python must execute it and return its result.
        messages.append(
            {
                "role": "assistant",
                "content": message.content,
                "tool_calls": [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {
                            "name": call.function.name,
                            "arguments": call.function.arguments,
                        },
                    }
                    for call in tool_calls
                ],
            }
        )
        for call in tool_calls:
            name = call.function.name
            try:
                arguments = json.loads(call.function.arguments or "{}")
                if not isinstance(arguments, dict):
                    raise ValueError("Tool arguments must be a JSON object.")
                if name != "get_weather":
                    raise ValueError(
                        "The model requested an unknown tool: {}.".format(name)
                    )
                city = arguments.get("city")
                if not isinstance(city, str):
                    raise ValueError("The city tool argument must be a string.")
                result = get_weather(city)
            except (RuntimeError, ValueError) as error:
                result = {"error": str(error)}

            # WEATHER TOOL RESPONSE: send Python's result back to Groq.
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "name": name,
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )

    raise RuntimeError(
        "The chatbot reached the {}-round weather tool-call limit without "
        "a final answer.".format(MAX_WEATHER_TOOL_ROUNDS)
    )


def _render_chat_history() -> None:
    active_id = st.session_state["active_conversation_id"]
    messages = st.session_state["conversations"][active_id]["messages"]
    for message in messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message.get("files"):
                st.caption("Attached: {}".format(", ".join(message["files"])))
            if message.get("tools_used"):
                st.caption(
                    "Tools used for this answer: {}".format(
                        ", ".join(message["tools_used"])
                    )
                )


def main() -> None:
    st.set_page_config(page_title="Anything", page_icon="💬")
    _initialize_conversations()
    api_key = _get_groq_api_key()
    model = DEFAULT_MODEL

    with st.sidebar:
        st.title("Anything")
        if st.button("New chat", use_container_width=True):
            _new_conversation()
            st.rerun()

        conversations = sorted(
            (
                (conversation_id, conversation)
                for conversation_id, conversation in st.session_state["conversations"].items()
                if conversation["messages"]
            ),
            key=lambda item: item[1]["updated_at"],
            reverse=True,
        )
        for conversation_id, conversation in conversations:
            if st.button(
                conversation["title"],
                key="conversation_{}".format(conversation_id),
                type=(
                    "primary"
                    if conversation_id == st.session_state["active_conversation_id"]
                    else "secondary"
                ),
                use_container_width=True,
            ):
                st.session_state["active_conversation_id"] = conversation_id
                st.rerun()

    _render_chat_history()

    chat_input = st.chat_input(
        "Message...",
        accept_file=True,
        file_type=["log", "txt"],
        max_upload_size=2,
    )
    if chat_input is None:
        return

    question = chat_input.text.strip()
    original_question = question
    uploaded_files = chat_input.files
    if not question and not uploaded_files:
        return
    if not api_key:
        st.error(
            "Set GROQ_API_KEY in the environment, .env file, or Streamlit secrets."
        )
        return
    if not model:
        st.error("Set DEFAULT_MODEL in chatbot_memory_demo.py.")
        return

    if not question:
        question = "Please analyze the attached log file."
    agent_mentions = {
        match.group(0).casefold()
        for match in AGENT_MENTION_PATTERN.finditer(question)
    }
    if len(agent_mentions) > 1:
        st.error("Use one agent mention per message.")
        return
    agent_mention = next(iter(agent_mentions), "")
    agent_request = AGENT_MENTION_PATTERN.sub("", question).strip()
    if agent_mention == "@log-analyst" and not agent_request:
        agent_request = (
            "Analyze the attached log file and explain the important findings."
        )
    elif agent_mention == "@coding-agent" and not agent_request:
        agent_request = "Help me with my coding task."

    try:
        attached_logs, filenames, truncated = _read_chat_files(uploaded_files)
    except UnicodeDecodeError as error:
        st.error("Could not read the attached file as UTF-8 text: {}".format(error))
        return

    if truncated:
        attached_logs += "\n\n[Only the first {:,} characters were included.]".format(
            MAX_LOG_CHARS
        )

    try:
        with st.spinner("Thinking..."):
            tools_used = []
            if agent_mention == "@log-analyst":
                result = run_log_analysis(
                    log_text=attached_logs,
                    user_request=agent_request,
                    api_key=api_key,
                    model=model,
                )
                answer = result["summary"]
                tools_used = list(result["tool_results"])
            elif agent_mention == "@coding-agent":
                answer = run_coding_agent(
                    user_request=agent_request,
                    api_key=api_key,
                    model=model,
                    attached_context=attached_logs,
                )
            else:
                active_id = st.session_state["active_conversation_id"]
                history = st.session_state["conversations"][active_id]["messages"]
                answer = _run_chatbot(
                    question, attached_logs, api_key, model, history
                )
    except GroqError as error:
        st.error("Groq request failed: {}".format(error))
        return
    except (RuntimeError, ValueError) as error:
        st.error("Agent failed: {}".format(error))
        return

    if not answer.strip():
        st.warning("The model returned an empty answer. Try another message.")
        return

    active_id = st.session_state["active_conversation_id"]
    conversation = st.session_state["conversations"][active_id]
    if not conversation["messages"]:
        conversation["title"] = _conversation_title(original_question, filenames)
    conversation["messages"].append(
        {"role": "user", "content": question, "files": filenames}
    )
    conversation["messages"].append(
        {"role": "assistant", "content": answer, "tools_used": tools_used}
    )
    conversation["updated_at"] = time.time_ns()
    st.rerun()


if __name__ == "__main__":
    main()
