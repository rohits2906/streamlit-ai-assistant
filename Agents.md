#Teaching the Log Analyst

This demo keeps one ChatGPT-style conversation for every lesson. The agent runs
only when a student explicitly mentions `@log-analyst`.

## Classroom sequence

1. **Start with chat.** Attach a `.log` or `.txt` file and ask, “Analyze this
   log.” Do not type `@log-analyst`. This is the ordinary chatbot response.
2. **Create an agent with prompting.** The agent's prompt is defined in the
   backend in `agents/log_analysis_agent.py` and is not shown in the UI. Ask the
   same question with `@log-analyst` at the beginning. The backend prompt is
   sent as the system instruction; there are no tools or skills attached yet.
3. **Attach tools.** In `agents/log_analysis_agent.py`, change
   `ATTACH_LOG_TOOLS` to `True` and restart the app. Ask the same question
   again. Groq chooses which functions to call; Python runs them and returns
   their results to Groq for the final answer.
4. **Add a skill.** Change `ATTACH_LOG_ANALYSIS_SKILL` to `True` and restart.
   The reusable skill instructions are added to the agent prompt. Run the
   question again and compare the response.

The UI shows the conversation and attachments, with recent chats in the left
sidebar. Recent chats are kept in the current Streamlit session. Prompts, tools,
and skill configuration stay in the backend; inspect their source files when
teaching those concepts. Attachments are sent to Groq when submitted, so use
sample logs for classroom demos, not sensitive production logs.

## Run locally (Windows)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install streamlit groq python-dotenv
.\.venv\Scripts\activate
python -m streamlit run chatbot_memory_demo.py
```

Set `GROQ_API_KEY` in the environment or in a `.env` file. The model defaults
to `openai/gpt-oss-120b` in `chatbot_memory_demo.py`. -->
