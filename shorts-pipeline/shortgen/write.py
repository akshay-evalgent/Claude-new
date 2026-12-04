"""Optional first step: ask a local language model (through Ollama) to draft a storyboard for a topic.

Any chat model can do this job instead: give it the text of storyboard_prompt.md and your topic,
save the JSON it returns, and run `shortgen check` on the file.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path

from .storyboard import StoryboardError, prepare

PROMPT = Path(__file__).with_name("storyboard_prompt.md")


def _chat(host: str, model: str, messages: list[dict], timeout: int = 900) -> str:
    body = json.dumps({"model": model, "messages": messages, "stream": False, "format": "json",
                       "options": {"temperature": 0.7}}).encode()
    req = urllib.request.Request(host.rstrip("/") + "/api/chat", data=body, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())["message"]["content"]
    except urllib.error.URLError as exc:
        raise RuntimeError(f"could not reach Ollama at {host} ({exc}). Start it with `ollama serve` and pull the model "
                           f"with `ollama pull {model}`.") from exc


def strip_private(sb: dict) -> dict:
    """Remove the fields `prepare` adds for its own use, so the saved file stays hand-editable."""
    for beat in sb["beats"]:
        for shot in beat["shots"]:
            shot.pop("_until_word", None)
    return sb


def draft(topic: str, model: str, host: str = "http://localhost:11434", seconds: int = 75, attempts: int = 3, log=print) -> dict:
    messages = [{"role": "system", "content": PROMPT.read_text(encoding="utf-8")},
                {"role": "user", "content": f"Topic: {topic}\nTarget length: about {seconds} seconds of speech."}]
    last_error = ""
    for attempt in range(1, attempts + 1):
        reply = _chat(host, model, messages)
        try:
            return strip_private(prepare(json.loads(reply)))
        except (json.JSONDecodeError, StoryboardError) as exc:
            last_error = str(exc)
            log(f"  draft {attempt} was not usable, asking for a fix")
            messages += [{"role": "assistant", "content": reply},
                         {"role": "user", "content": f"That storyboard has problems. Fix them and return the full JSON again.\n{last_error}"}]
    raise RuntimeError(f"the model did not produce a valid storyboard in {attempts} tries. Last problem:\n{last_error}")
