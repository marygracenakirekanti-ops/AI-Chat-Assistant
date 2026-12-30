# Gemini Chat Assistant

A beginner-friendly AI chat application built with **Python, Streamlit and the Google Gemini API**. Ask questions, maintain a conversation, customize the assistant and monitor token usage without putting an API key in the source code.

## Features

- AI-generated answers, Markdown and code blocks
- Session-based conversation history; follow-up questions use up to eight completed turns
- System message, user message and assistant message roles
- Editable system prompt and custom instructions
- Model selection, temperature (where supported) and maximum output tokens
- Optional schema-validated JSON responses
- Input, output, thinking and total token counts from Gemini
- Estimated paid-tier cost in USD, with session stopping thresholds
- Environment-variable authentication and sanitized error messages
- Clear chat and download the conversation as JSON
- Responsive Streamlit interface with a settings sidebar
- Offline unit and Streamlit UI tests

## Folder structure

```text
gemini-chat-assistant/
├── app.py                    # Main Streamlit UI
├── assistant.py              # Gemini integration, schema, token accounting
├── requirements.txt          # Python dependencies
├── .env.example              # Safe environment-variable template
├── .gitignore                # Protects secrets and local files
├── README.md                 # Setup, explanation and deployment
├── .streamlit/
│   └── config.toml            # App theme and safe error settings
└── tests/
    ├── test_assistant.py      # Mocked API and helper unit tests
    └── test_app.py            # Offline Streamlit UI tests
```

Your personal `.env` file is created locally and is intentionally excluded from this project.

## 1. Install the tools

Install [Python 3.12](https://www.python.org/downloads/), [VS Code](https://code.visualstudio.com/) and [Git](https://git-scm.com/downloads). In VS Code, install the Microsoft Python extension. On Windows, enable **Add Python to PATH** when installing Python.

Extract the ZIP, open VS Code, select **File → Open Folder**, and choose the inner `gemini-chat-assistant` folder containing `app.py`. Open **Terminal → New Terminal**.

Check Python:

```powershell
python --version
```

## 2. Create a virtual environment

Run these commands in the VS Code PowerShell terminal (Windows):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If Windows blocks PowerShell activation, you can use the virtual environment directly without changing security settings:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

For macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

In VS Code, press Ctrl+Shift+P (Cmd+Shift+P on macOS), choose **Python: Select Interpreter**, and select the Python executable inside `.venv`. Use Python 3.12 for both local and cloud setups.

## 3. Get a Gemini API key

1. Visit [Google AI Studio API Keys](https://aistudio.google.com/apikey).
2. Sign in with your Google account and accept the terms if prompted.
3. Use your newly generated default key or choose **Create API key**, selecting or creating a project.
4. Copy your key privately. Never paste it into GitHub, this README, chat prompts, screenshots, or messages.
5. Confirm the project's Gemini model access, rate limits and billing tier in AI Studio. Free-tier availability and quotas vary; paid use can incur charges.

## 4. Configure the API key locally

Create the real `.env` file by copying the example.

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Windows Command Prompt:

```bat
copy .env.example .env
```

macOS/Linux:

```bash
cp .env.example .env
```

Open the new **.env** file in VS Code and replace the placeholder:

```dotenv
GEMINI_API_KEY=your_gemini_api_key_here
```

Only use your actual key in the local `.env` file or deployment Secrets field. The application reads it server-side with `os.getenv()`. `load_dotenv(override=False)` loads local settings without overriding an already configured environment variable.

## 5. Run your application

From the project folder in the activated virtual environment:

```powershell
python -m streamlit run app.py
```

If you did not activate the environment on Windows:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Streamlit starts a local server, normally at [http://localhost:8501](http://localhost:8501). Open that address if your browser does not open automatically. Stop the server by pressing Ctrl+C in the terminal.

Try sending these messages:

1. "My name is Mary."
2. "What is my name?"
3. "Explain binary search using Python."

Turn on **Structured JSON response** and ask for a 3-day revision plan; turn it off for a natural Markdown response.

## 6. Understand how the code works

### Step 1 — Import libraries and read the secret

```python
import os
from dotenv import load_dotenv

load_dotenv(override=False)
api_key = os.getenv("GEMINI_API_KEY", "")
```

Python reads the key from the server environment. No key is stored in the code or sent to the browser. The app disables chat when the key is missing or still a placeholder.

### Step 2 — Store messages in Streamlit session state

```python
if "messages" not in st.session_state:
    st.session_state.messages = []
```

Every Streamlit interaction reruns the script. Session state retains the list between reruns for one browser session. Each successful question and answer is stored as a pair of dictionaries.

Example representation:

```python
messages = [
    {"role": "user", "text": "What is a list?"},
    {"role": "assistant", "text": "A list is an ordered collection."}
]
```

The system message is stored in its editable widget, and sent as a separate `system_instruction` rather than pretending it is a user message. Custom instructions are appended to that system configuration. Updated instructions apply to future requests.

| Role | Purpose | Gemini API representation |
|---|---|---|
| System | Guides the assistant's behavior | `system_instruction` |
| User | The question or instruction | `role="user"` |
| Assistant | AI-generated answer | `role="model"` |

The app displays all completed turns, but sends only the last eight completed turns and the new question to control context size and cost. Chat history is not stored in a database; a browser reload, session expiry or server restart may clear it. You can save a copy via **Download chat** (the export contains the current system/custom instructions, not historical settings for every response).

### Step 3 — Send a request to Gemini

`build_contents()` converts the UI message roles into Gemini `Content` objects. `generate_reply()` combines the system message, custom instructions and generation settings, and makes a server-side request using the official `google-genai` SDK.

Simplified core:

```python
from google import genai
from google.genai import types

with genai.Client(api_key=api_key) as client:
    response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents="Explain a Python list.",
        config=types.GenerateContentConfig(
            system_instruction="Explain clearly.",
            temperature=0.7,
            max_output_tokens=1024,
        ),
    )
```

The complete function in `assistant.py` adds message history, optional JSON schema, a request timeout and a minimal thinking setting. It closes the client after the request. No automatic app-level retries are used.

### Step 4 — Customize generation settings

| Setting | What it does |
|---|---|
| Model | Choose Gemini 3.1 Flash-Lite or Gemini Helium |
| Temperature | Controls randomness where supported; default 0.7 |
| Maximum output tokens | Caps generated output; thinking may also use the output allowance |
| System message | Defines how the assistant should behave |
| Custom instructions | Adds preferences such as "use Telugu and English" |
| Structured JSON | Requests predictable JSON instead of free-form Markdown |

Default model: **Gemini 3.1 Flash-Lite**, chosen because it is cost-efficient and can accept the temperature setting. Google lists a planned shutdown for **May 7, 2027**; if the model becomes unavailable, choose **Gemini Helium**. Newer Gemini models deprecate/ignore custom temperature values, so the app disables its slider and omits that parameter for Helium. This is intentional, not a UI bug. Review model availability and pricing before future deployment.

### Step 5 — Structured responses

A Pydantic model describes the required fields in structured mode. Gemini receives the actual JSON schema, not just a prompt asking for JSON. The response is validated before displaying it.

Example valid response:

```json
{
  "title": "Binary Search",
  "answer": "Binary search repeatedly divides a sorted search range in half.",
  "key_points": ["Requires sorted data", "Time complexity is O(log n)"],
  "next_steps": ["Practice on a sorted array"]
}
```

If JSON fails validation (for example if the response was cut short), a warning appears and the raw reply is displayed instead. The user can raise the output limit and ask again.

### Step 6 — Token usage and API cost management

A token is a piece of text that the model processes. `usage_metadata` provides actual reported input, output, thinking and total tokens for each response. The app adds these into session totals.

The estimated full-rate text-only cost formula is:

```text
Estimated USD =
  (input_tokens × input_rate
   + (output_tokens + thinking_tokens) × output_rate) / 1,000,000
```

Rates used in this project, verified on December 29, 2026 (USD per million tokens):

| Model | Input | Output, including thinking |
|---|---:|---:|
| Gemini 3.1 Flash-Lite | $0.25 | $1.50 |
| Gemini Helium | $1.50 | $7.50 |

For example, 1,000 input tokens, 500 output tokens and no thinking tokens on Flash-Lite give an estimated paid-tier cost of $0.001.

The estimate does **not** represent your actual invoice; free-tier usage may cost $0, and caching, discounts and other billing rules can change the amount. The app charges no fee itself. Update the rate constants in `assistant.py` when [official pricing](https://ai.google.dev/gemini-api/docs/pricing) changes.

Basic cost controls:

- 4,000 characters maximum per question and 2,000 characters per instruction field.
- Last eight completed conversation turns only.
- Maximum output token slider from 256 to 4,096.
- Maximum 30 API request attempts per browser session (failed attempts count too).
- New requests stop after **100,000 reported session tokens** have been reached.
- The token threshold is checked between requests; one request may cross it. Missing usage is flagged, not assumed free.
- Clear chat does not reset the usage counters or limits.

**Important:** These are basic per-session safeguards, not account-wide rate limits or a guaranteed monetary spending limit. New sessions can start fresh. For an internet-facing app, restrict who can use it or add authentication, durable per-user usage limits, and provider-side quota/budget safeguards. A public app uses the owner's API key and may consume the owner's quota or money. Budget alerts alone do not guarantee a hard spending cap. Use a free or restricted project where available and monitor your usage frequently.

### Step 7 — Error handling

A missing key disables input. `friendly_error()` maps common HTTP codes to safe messages:

- 401/403: authentication or permission issues
- 400: invalid request/configuration/key
- 404: model unavailable
- 429: quota or rate limit
- 5xx: temporary service issue
- Timeout or connection issue: try again later

The app never prints raw API exceptions, keys or request headers. Failed prompts are not inserted into successful conversation history; the user can retry them. Any request with unavailable token metadata is shown as unknown usage, not a zero-cost result.

### Step 8 — Clear or export history

**Clear chat** clears displayed messages and error state while retaining cost/usage counters and settings. **Download chat** saves a JSON transcript locally; do not share transcripts containing personal information.

## 7. Test your project

Run all offline tests (no real API call, key or charge required):

```powershell
python -m unittest discover -s tests -v
```

The test suite covers role conversion, history limits, structured output, temperature behavior, cost and thinking tokens, errors, missing keys, conversation rendering, clear chat, and request limits. The real API response must be checked separately using your own key.

## 8. Upload to GitHub

1. Sign in to [GitHub](https://github.com/) and choose [New repository](https://github.com/new).
2. Name it `gemini-chat-assistant`.
3. Choose Public for a portfolio repository, or Private while developing. A public source repository does not need to contain the API key.
4. Leave the repository empty (do not add a README or .gitignore because this project already has them).
5. Click **Create repository**.
6. In your VS Code terminal, inside the project folder:

```bash
git init
git add .
git status
```

**Before committing, inspect the staged files.** You should see `.env.example`, but never `.env` or `.streamlit/secrets.toml`. To check the tracked/staged paths:

```bash
git ls-files
```

If Git asks for your identity, configure it using your own name and GitHub email, then continue.

```bash
git commit -m "Build Gemini AI chat assistant"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/gemini-chat-assistant.git
git push -u origin main
```

Replace `YOUR_USERNAME` with your own GitHub username. Authenticate via Git Credential Manager or VS Code's GitHub sign-in dialog if prompted. Refresh the GitHub repository to confirm the files are there.

For later updates:

```bash
git add .
git status
git commit -m "Improve chat assistant"
git push
```

If you accidentally publish a key, **revoke/rotate it immediately** in Google AI Studio, then remove it from Git tracking and history. Deleting it from the latest commit alone is not enough.

## 9. Deploy to Streamlit Community Cloud

1. Visit [Streamlit Community Cloud](https://share.streamlit.io/) and sign in with your GitHub account.
2. Connect/create the workspace, then choose **Create app → Yup, I have an app** (the wording may vary).
3. Select your repository, branch `main`, and main file path `app.py`.
4. Open **Advanced settings**, choose Python **3.12**, and paste a root-level environment secret into the **Secrets** field:

```toml
GEMINI_API_KEY = "your_gemini_api_key_here"
```

Replace the example value with your actual key **only in the private Secrets field**. Do not upload a local `.env` or `secrets.toml`. Root-level Streamlit secrets are also exposed as environment variables, so the application can read them with `os.getenv()`.

5. Save the advanced settings, choose Deploy, and wait for dependencies to install.
6. Open the deployed application URL, send a test question and inspect the token counter.
7. Before sharing, review app visibility and access controls, provider quotas and your billing tier. For a personal/student demo, restrict app access where available rather than making your API key-backed app public without controls.

If you change the API key later, update it under your deployed app settings → Secrets. Pushing source code changes to GitHub updates the deployed app.

### Troubleshooting

| Problem | What to check |
|---|---|
| 'python' is not recognized | Install Python and restart VS Code; check PATH |
| ModuleNotFoundError | Activate/select .venv, then reinstall requirements |
| Setup required | Copy the example to .env locally or add the Cloud secret |
| API authentication failed | Recheck key, project permissions, restrictions; allow new keys time to activate |
| 429 / rate limit | Check quota and billing tier; wait |
| No answer / incomplete JSON | Increase output limit or shorten your request |
| Model unavailable | Switch model and review current model docs |
| Usage estimate differs from billing | Check actual provider usage and rates |
| Deployment error | Confirm app.py is at repo root and requirements.txt was committed; inspect Cloud logs |

## Skills demonstrated

Python, REST-style API integration through a Python SDK, environment variables, session state, role-based prompting, Pydantic JSON validation, exception handling, usage accounting, unit tests, Git/GitHub, and Streamlit Cloud deployment.

## Official documentation

- [Gemini API keys](https://ai.google.dev/gemini-api/docs/api-key)
- [Gemini GenerateContent text generation](https://ai.google.dev/gemini-api/docs/generate-content/text-generation)
- [Structured output](https://ai.google.dev/gemini-api/docs/generate-content/structured-output)
- [Gemini models](https://ai.google.dev/gemini-api/docs/models)
- [Gemini model deprecations](https://aistudio.google.com/docs/deprecations)
- [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing)
- [Streamlit deployment](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
- [Streamlit Cloud secrets](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)
- [GitHub documentation](https://docs.github.com/)

## Privacy and limitations

Conversation text is sent to Gemini to produce answers; do not include passwords, credentials or private personal data. Generated content can be wrong; verify important answers. The project has no persistent database, public-user sign-in, or account-wide billing enforcement. The offline suite uses mocked Gemini responses. A live end-to-end test and actual deployment require your own authorized Gemini API key and GitHub/Streamlit accounts.
