# Log Analyst Chat Demo

A small Streamlit chat app for comparing regular chat with prompt-driven
agents. Mention `@log-analyst` for log analysis or `@coding-agent` for coding
help. The log agent can optionally use deterministic log tools and additional
skill instructions.

## Requirements

- Windows
- Python 3.10 or newer
- A [Groq API key](https://console.groq.com/keys)

The full `requirements.txt` includes PyTorch and sentence-transformers, so
installing all dependencies may take a while and use several gigabytes of disk
space.

## Set up and run (Windows PowerShell)

Open PowerShell in the repository folder, then create and activate a virtual
environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the declared dependencies and start the app:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run chatbot_memory_demo.py
```

Streamlit prints a local URL (usually `http://localhost:8501`) to open in your
browser.

If PowerShell prevents virtual-environment activation, you can run the
environment's Python directly instead:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run chatbot_memory_demo.py
```

## Configure the Groq API key

The app reads `GROQ_API_KEY` from the process environment or a `.env` file in
the repository folder. For the current PowerShell session, set it before
starting Streamlit:

```powershell
$env:GROQ_API_KEY = "your-groq-api-key"
python -m streamlit run chatbot_memory_demo.py
```

Alternatively, create a `.env` file in the repository folder:

```text
GROQ_API_KEY=your-groq-api-key
OPENWEATHER_API_KEY=your-openweathermap-api-key
```

The weather example at `tools/weather.py` reads `OPENWEATHER_API_KEY` from this
file. Do not commit `.env` or share your API keys. The app uses
`openai/gpt-oss-120b` by default; change `DEFAULT_MODEL` in
`chatbot_memory_demo.py` to use another model available to your Groq account.

## Try the demo

1. Attach a `.log` or `.txt` file and ask a question without mentioning
   `@log-analyst` to use the regular chatbot.
2. Ask again with `@log-analyst` in the message to use the log-analysis
   agent's prompt.
3. Use `@coding-agent` to get coding guidance. Its editable system prompt is
   `CODING_AGENT_PROMPT` in `agents/coding_agent.py`. It provides code and test
   suggestions but cannot inspect or modify workspace files or execute code.
4. To enable function tools, set `ATTACH_LOG_TOOLS = True` in
   `agents/log_analysis_agent.py`, then restart the app.
5. To add the reusable analysis skill instructions to the log agent, set
   `ATTACH_LOG_ANALYSIS_SKILL = True` in the same file, then restart.

The tools and skill are disabled by default. Recent conversations are held only
in the current Streamlit session. Uploaded files are sent to Groq as part of
the request, so use sample logs rather than sensitive production logs. Uploads
are limited to 2 MB, and the app truncates combined log text above 100,000
characters.

## Project layout

- `chatbot_memory_demo.py` — Streamlit interface and ordinary chat flow.
- `agents/chat_prompt.py` — system prompt used by regular chat.
- `agents/coding_agent.py` — coding-agent system prompt and Groq request.
- `agents/log_analysis_agent.py` — agent prompt, optional tools/skill, and
  Groq tool-calling loop.
- `tools/log_tools.py` — deterministic log parsing and error extraction.
- `skills/log_analysis.py` — reusable log-analysis instructions.
- `Agents.md` — classroom walkthrough and teaching sequence.

Run the coding-agent unit tests with:

```powershell
python -m unittest discover -s tests -v
```