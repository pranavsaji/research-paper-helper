"""
Unified LLM client — supports Anthropic (Claude) and DeepSeek.

Usage:
    from model_router import llm, stream_llm, PROVIDER

    # one-shot
    text = llm(prompt="...", role="fast")   # role: fast | quality

    # streaming (generator)
    for token in stream_llm(prompt="...", role="quality"):
        print(token, end="")

Set MODEL_PROVIDER=anthropic (default) or deepseek in .env.
Set DEEPSEEK_API_KEY in .env for DeepSeek.
"""
import os
from typing import Generator

from dotenv import load_dotenv

load_dotenv()

PROVIDER = os.getenv("MODEL_PROVIDER", "anthropic").lower()

# ── Model names (overridable via .env) ───────────────────────────────────────
# Anthropic: override with ANTHROPIC_FAST_MODEL / ANTHROPIC_QUALITY_MODEL
# Fallback to generic FAST_MODEL/QUALITY_MODEL, then hardcoded defaults
ANTHROPIC_FAST    = os.getenv("ANTHROPIC_FAST_MODEL",    os.getenv("FAST_MODEL",    "claude-sonnet-4-6"))
ANTHROPIC_QUALITY = os.getenv("ANTHROPIC_QUALITY_MODEL", os.getenv("QUALITY_MODEL", "claude-opus-4-7"))
# DeepSeek: override with DEEPSEEK_FAST_MODEL / DEEPSEEK_QUALITY_MODEL
DEEPSEEK_FAST     = os.getenv("DEEPSEEK_FAST_MODEL",     "deepseek-chat")
DEEPSEEK_QUALITY  = os.getenv("DEEPSEEK_QUALITY_MODEL",  "deepseek-reasoner")

# ── Lazy client singletons ───────────────────────────────────────────────────
_anthropic_client = None
_deepseek_client  = None


def _get_anthropic():
    global _anthropic_client
    if _anthropic_client is None:
        import anthropic
        _anthropic_client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    return _anthropic_client


def _get_deepseek():
    global _deepseek_client
    if _deepseek_client is None:
        from openai import OpenAI
        _deepseek_client = OpenAI(
            api_key=os.getenv("DEEPSEEK_API_KEY", ""),
            base_url="https://api.deepseek.com",
        )
    return _deepseek_client


def _model(role: str) -> str:
    if PROVIDER == "deepseek":
        return DEEPSEEK_QUALITY if role == "quality" else DEEPSEEK_FAST
    return ANTHROPIC_QUALITY if role == "quality" else ANTHROPIC_FAST


# ── One-shot call ────────────────────────────────────────────────────────────
def llm(prompt: str, role: str = "fast", max_tokens: int = 2000, system: str = "") -> str:
    """Return the full completion as a string."""
    if PROVIDER == "deepseek":
        return _deepseek_call(prompt, role, max_tokens, system)
    return _anthropic_call(prompt, role, max_tokens, system)


def _anthropic_call(prompt: str, role: str, max_tokens: int, system: str) -> str:
    client = _get_anthropic()
    messages = [{"role": "user", "content": prompt}]
    kwargs = dict(model=_model(role), max_tokens=max_tokens, messages=messages)
    if system:
        kwargs["system"] = system
    msg = client.messages.create(**kwargs)
    return msg.content[0].text.strip()


def _deepseek_call(prompt: str, role: str, max_tokens: int, system: str) -> str:
    client = _get_deepseek()
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    resp = client.chat.completions.create(
        model=_model(role),
        messages=messages,
        max_tokens=max_tokens,
        stream=False,
    )
    content = resp.choices[0].message.content or ""
    # DeepSeek-R1 may include <think>...</think> reasoning — strip it
    if "<think>" in content and "</think>" in content:
        content = content.split("</think>")[-1].strip()
    return content.strip()


# ── Streaming call ───────────────────────────────────────────────────────────
def stream_llm(
    prompt: str,
    role: str = "quality",
    max_tokens: int = 2000,
    system: str = "",
) -> Generator[str, None, None]:
    """Yield text tokens as they stream from the model."""
    if PROVIDER == "deepseek":
        yield from _deepseek_stream(prompt, role, max_tokens, system)
    else:
        yield from _anthropic_stream(prompt, role, max_tokens, system)


def _anthropic_stream(prompt: str, role: str, max_tokens: int, system: str):
    client = _get_anthropic()
    messages = [{"role": "user", "content": prompt}]
    kwargs = dict(model=_model(role), max_tokens=max_tokens, messages=messages)
    if system:
        kwargs["system"] = system
    with client.messages.stream(**kwargs) as stream:
        for text in stream.text_stream:
            yield text


def _deepseek_stream(prompt: str, role: str, max_tokens: int, system: str):
    client = _get_deepseek()
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    in_think = False
    with client.chat.completions.create(
        model=_model(role),
        messages=messages,
        max_tokens=max_tokens,
        stream=True,
    ) as stream:
        for chunk in stream:
            delta = chunk.choices[0].delta.content or ""
            # Strip <think> blocks from streamed output
            if "<think>" in delta:
                in_think = True
            if in_think:
                if "</think>" in delta:
                    in_think = False
                    delta = delta.split("</think>")[-1]
                else:
                    continue
            if delta:
                yield delta
