"""Streamlit interface for a beginner-friendly Gemini chat assistant."""
import json
import os

import streamlit as st
from dotenv import load_dotenv

from assistant import (
    DEFAULT_MODEL, DEFAULT_SYSTEM, HISTORY_TURNS, MODELS, REQUEST_LIMIT,
    TOKEN_LIMIT, friendly_error, generate_reply,
)

st.set_page_config(page_title="Gemini Chat Assistant", page_icon="✦", layout="centered")
load_dotenv(override=False)

# Local: .env. Community Cloud: root-level secrets become environment variables.
api_key = os.getenv("GEMINI_API_KEY", "").strip()
key_ready = bool(api_key and api_key != "your_gemini_api_key_here")

# Streamlit reruns this file on interaction. Session state remembers chat and usage.
if "messages" not in st.session_state:
    st.session_state.messages = []
if "usage" not in st.session_state:
    st.session_state.usage = {"input": 0, "output": 0, "thinking": 0, "total": 0, "cost": 0.0}
if "attempts" not in st.session_state:
    st.session_state.attempts = 0
if "unknown_usage" not in st.session_state:
    st.session_state.unknown_usage = 0
if "last_error" not in st.session_state:
    st.session_state.last_error = ""
if "failed_prompt" not in st.session_state:
    st.session_state.failed_prompt = ""

st.markdown("""
<style>
.block-container {max-width: 900px; padding-top: 2.5rem; padding-bottom: 5rem;}
[data-testid="stChatMessage"] {border: 1px solid rgba(128,128,128,.18); border-radius: 16px; padding: 1rem;}
[data-testid="stMetric"] {border: 1px solid rgba(128,128,128,.20); border-radius: 12px; padding: .75rem;}
@media (max-width: 640px) {.block-container {padding-top: 1.25rem;}}
</style>
""", unsafe_allow_html=True)


def clear_chat():
    """Clear visible conversation without resetting the request/cost limits."""
    st.session_state.messages = []
    st.session_state.last_error = ""
    st.session_state.failed_prompt = ""


# Sidebar: settings and usage controls.
with st.sidebar:
    st.header("Assistant settings")
    model = st.selectbox(
        "Model", list(MODELS), index=list(MODELS).index(DEFAULT_MODEL),
        format_func=lambda name: MODELS[name]["label"],
    )
    temperature = st.slider(
        "Temperature", 0.0, 2.0, 0.7, 0.1,
        disabled=not MODELS[model]["temperature"],
        help="Lower = more focused; higher = more varied. Newer models may ignore this setting.",
    )
    if not MODELS[model]["temperature"]:
        st.caption("Temperature is not supported by this model; its own default is used.")
    max_tokens = st.select_slider(
        "Maximum output tokens", options=[256, 512, 1024, 2048, 4096], value=1024,
        help="Caps generated output; thinking tokens may also use this allowance.",
    )
    structured = st.toggle("Structured JSON response", value=False)
    with st.expander("System & custom instructions"):
        system_instruction = st.text_area("System message", DEFAULT_SYSTEM, max_chars=2000, height=110)
        custom_instructions = st.text_area(
            "Custom instructions", placeholder="Example: Explain in simple English and Telugu.",
            max_chars=2000, height=100,
        )
        st.caption(f"Only the last {HISTORY_TURNS} completed conversation turns are sent to Gemini.")

    st.divider()
    st.subheader("Session usage")
    usage = st.session_state.usage
    st.metric("Total reported tokens", f"{usage['total']:,}")
    st.metric("Estimated paid-tier cost", f"${usage['cost']:.6f}")
    st.progress(min(usage["total"] / TOKEN_LIMIT, 1.0), text=f"{usage['total']:,} / {TOKEN_LIMIT:,} token stopping threshold")
    st.caption(f"Request attempts: {st.session_state.attempts} / {REQUEST_LIMIT}")
    with st.expander("Token breakdown & pricing"):
        st.write("Input:", f"{usage['input']:,}")
        st.write("Output:", f"{usage['output']:,}")
        st.write("Thinking:", f"{usage['thinking']:,}")
        rates = MODELS[model]
        st.caption(f"Selected model: ${rates['input_rate']:.2f} input / ${rates['output_rate']:.2f} output per 1M tokens (USD).")
        st.caption("Estimate at full standard paid rates; free tier, caching and billing differences are not applied.")
        st.markdown("[Official pricing](https://ai.google.dev/gemini-api/docs/pricing)")
    if st.session_state.unknown_usage:
        st.warning(f"{st.session_state.unknown_usage} attempt(s) have unknown usage; totals may be incomplete.")
    st.button("Clear chat", on_click=clear_chat, use_container_width=True)
    if st.session_state.messages:
        export = [{"role": "system", "text": system_instruction, "custom_instructions": custom_instructions}]
        export += st.session_state.messages
        st.download_button(
            "Download chat", json.dumps(export, indent=2, ensure_ascii=False),
            file_name="conversation.json", mime="application/json", use_container_width=True,
        )
    st.caption("Clear chat does not reset usage. Limits are per browser session, not a billing cap.")

st.title("✦ Gemini Chat Assistant")
st.caption("Ask questions, learn new concepts, and explore ideas with AI.")
if not key_ready:
    st.warning("Setup required: add GEMINI_API_KEY to your local .env or Streamlit Cloud Secrets.")
    st.markdown("[Get a Gemini API key](https://aistudio.google.com/apikey)")
else:
    st.caption(f"● API key configured · {MODELS[model]['label']} (connection checked on first request)")

limit_reached = (
    st.session_state.attempts >= REQUEST_LIMIT
    or st.session_state.usage["total"] >= TOKEN_LIMIT
)
if limit_reached:
    st.warning("Session limit reached. Check your provider usage before starting another session.")

# Render earlier messages (assistant is called 'model' internally by Gemini).
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        if message.get("data") is not None:
            st.json(message["data"], expanded=True)
        else:
            st.markdown(message["text"])
        if message.get("warning"):
            st.warning(message["warning"])
        if message.get("usage") is not None:
            info = message["usage"]
            st.caption(f"{MODELS[message['model']]['label']} · {info['total']:,} tokens · Est. ${info['cost']:.6f}")

can_send = key_ready and not limit_reached
starter = None
if not st.session_state.messages:
    st.subheader("What would you like to explore?")
    st.write("Start with a question or try one of these examples.")
    for example in [
        "Explain Python lists with a simple example.",
        "Create a 7-day DSA study plan.",
        "Explain AI and machine learning in simple terms.",
    ]:
        if st.button(example, disabled=not can_send, use_container_width=True):
            starter = example

if st.session_state.last_error:
    st.error(st.session_state.last_error)
    if st.session_state.failed_prompt:
        with st.expander("Previous question"):
            st.write(st.session_state.failed_prompt)
            if st.button("Retry question", disabled=not can_send):
                starter = st.session_state.failed_prompt

typed = st.chat_input("Ask a question…", max_chars=4000, disabled=not can_send)
prompt = (typed or starter or "").strip()

if prompt and can_send:
    st.session_state.attempts += 1
    st.session_state.last_error = ""
    st.session_state.failed_prompt = ""
    with st.chat_message("user"):
        st.write(prompt)
    with st.spinner("Gemini is preparing your answer…"):
        try:
            result = generate_reply(
                api_key, model, st.session_state.messages, prompt,
                system_instruction, custom_instructions, temperature, max_tokens, structured,
            )
            # Even empty or invalid responses may consume billable tokens.
            if result["usage"] is None:
                st.session_state.unknown_usage += 1
            else:
                for key, value in result["usage"].items():
                    st.session_state.usage[key] += value
            if result["text"].strip():
                st.session_state.messages.append({"role": "user", "text": prompt})
                st.session_state.messages.append({"role": "assistant", **result})
            else:
                st.session_state.last_error = result["warning"]
                st.session_state.failed_prompt = prompt
        except Exception as error:
            # Do not render raw exception details or log the API key.
            st.session_state.unknown_usage += 1
            st.session_state.last_error = friendly_error(error)
            st.session_state.failed_prompt = prompt
    st.rerun()
