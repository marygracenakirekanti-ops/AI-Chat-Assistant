"""Gemini API integration, message conversion and cost calculation."""
from google import genai
from google.genai import types
from pydantic import BaseModel, Field, ValidationError

# Standard paid-tier text rates, USD per million tokens (29 Dec 2026).
# Check the official pricing page before deploying.
MODELS = {
    "gemini-3.1-flash-lite": {
        "label": "Gemini 3.1 Flash-Lite",
        "input_rate": 0.25,
        "output_rate": 1.50,
        "temperature": True,
    },
    "gemini-helium": {
        "label": "Gemini Helium",
        "input_rate": 1.50,
        "output_rate": 7.50,
        "temperature": False,
    },
}
DEFAULT_MODEL = "gemini-3.1-flash-lite"
DEFAULT_SYSTEM = "You are a helpful, accurate AI assistant. Explain clearly and use examples when useful."
TOKEN_LIMIT = 100_000
REQUEST_LIMIT = 30
HISTORY_TURNS = 8


class StructuredAnswer(BaseModel):
    """Schema Gemini must follow when structured output is selected."""
    title: str = Field(description="A short descriptive title")
    answer: str = Field(description="The main answer to the user's question")
    key_points: list[str] = Field(description="Important takeaways")
    next_steps: list[str] = Field(description="Suggested next actions; empty if not needed")


def build_contents(messages, prompt, history_turns=HISTORY_TURNS):
    """Convert UI roles to Gemini roles and include the latest complete turns."""
    recent = messages[-2 * history_turns:] if history_turns else []
    contents = []
    for message in recent:
        role = "model" if message["role"] == "assistant" else "user"
        contents.append(types.Content(
            role=role, parts=[types.Part(text=message["text"])]
        ))
    contents.append(types.Content(role="user", parts=[types.Part(text=prompt)]))
    return contents


def estimate_cost(model, input_tokens, output_tokens, thinking_tokens=0):
    """Estimate full-rate text cost; actual billing may differ."""
    rates = MODELS[model]
    return (
        input_tokens * rates["input_rate"]
        + (output_tokens + thinking_tokens) * rates["output_rate"]
    ) / 1_000_000


def read_usage(response, model):
    """Read Gemini's reported usage, including hidden thinking tokens."""
    metadata = response.usage_metadata
    if metadata is None:
        return None
    input_tokens = metadata.prompt_token_count
    if input_tokens is None or metadata.total_token_count is None:
        return None
    output_tokens = metadata.candidates_token_count or 0
    thinking_tokens = metadata.thoughts_token_count or 0
    return {
        "input": input_tokens,
        "output": output_tokens,
        "thinking": thinking_tokens,
        "total": metadata.total_token_count,
        "cost": estimate_cost(model, input_tokens, output_tokens, thinking_tokens),
    }


def generate_reply(api_key, model, messages, prompt, system_instruction,
                   custom_instructions, temperature, max_tokens, structured):
    """Send one request; return text, optional validated JSON and token usage."""
    system_text = system_instruction.strip() or DEFAULT_SYSTEM
    if custom_instructions.strip():
        system_text += "\n\nUser preferences:\n" + custom_instructions.strip()

    config = {
        "system_instruction": system_text,
        "max_output_tokens": max_tokens,
        "thinking_config": types.ThinkingConfig(thinking_level="minimal"),
    }
    # Newer Gemini models ignore temperature. Omit it for those models.
    if MODELS[model]["temperature"]:
        config["temperature"] = temperature

    if structured:
        config["response_mime_type"] = "application/json"
        config["response_json_schema"] = StructuredAnswer.model_json_schema()

    contents = build_contents(messages, prompt)
    # Keep the API key server-side. Never put it in a prompt or interface.
    with genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=60_000, retry_options=types.HttpRetryOptions(attempts=1)),
    ) as client:
        response = client.models.generate_content(
            model=model,
            contents=contents,
            config=types.GenerateContentConfig(**config),
        )

    usage = read_usage(response, model)
    text = response.text or ""
    finish_reason = response.candidates[0].finish_reason if response.candidates else None
    truncated = finish_reason == types.FinishReason.MAX_TOKENS
    result = {
        "text": text,
        "data": None,
        "usage": usage,
        "warning": None,
        "model": model,
    }

    if not text.strip():
        result["warning"] = (
            "No reply was returned. Try a different question or increase maximum output tokens."
        )
    elif structured:
        try:
            result["data"] = StructuredAnswer.model_validate_json(text).model_dump()
        except ValidationError:
            result["warning"] = (
                "The JSON response could not be validated. Try a higher output limit."
            )
    if truncated and text.strip():
        result["warning"] = "The response reached its output token limit. Increase the limit if needed."
    return result


def friendly_error(error):
    """Return safe messages, not raw exceptions that might contain credentials."""
    code = getattr(error, "code", None)
    if code is None:
        code = getattr(error, "status_code", None)
    if code in (401, 403):
        return "Authentication or access failed. Check your Gemini API key and project permissions."
    if code == 429:
        return "API quota or rate limit reached. Wait and check your project's usage limits."
    if code == 404:
        return "This model is unavailable for your project. Try the other model."
    if code == 400:
        return "Gemini rejected the request. Check the settings, API key or prompt length."
    if isinstance(code, int) and code >= 500:
        return "Gemini is temporarily unavailable. Please try again later."
    if isinstance(error, TimeoutError) or "timeout" in type(error).__name__.lower():
        return "The request timed out. Check your internet connection and try again."
    return "The request failed. Check your internet connection and Gemini API configuration."
