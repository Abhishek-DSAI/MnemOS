"""
Universal LLM Client & Worker Thread for Hovering HUD Overlay.
Features Auto-Switching Key Pool & Multi-Provider Failover (Google Gemini, OpenAI, Groq, Ollama).
"""

import json
import os
import logging
import requests
from PyQt6.QtCore import QThread, pyqtSignal

logger = logging.getLogger(__name__)

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "ai_config.json")

DEFAULT_PROVIDERS = {
    "Google Gemini (Auto-Failover)": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "default_model": "gemini-3.8-flash",
        "models": ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.5-flash", "gemini-2.5-pro"],
        "requires_key": True,
        "is_gemini_native": True,
        "key_hint": "Gemini API Keys (comma-separated for auto-failover)",
    },
    "Groq (Free/Fast)": {
        "base_url": "https://api.groq.com/openai/v1",
        "default_model": "llama-3.3-70b-versatile",
        "models": ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"],
        "requires_key": True,
        "is_gemini_native": False,
        "key_hint": "Groq API Keys (comma-separated)",
    },
    "OpenAI": {
        "base_url": "https://api.openai.com/v1",
        "default_model": "gpt-4o-mini",
        "models": ["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"],
        "requires_key": True,
        "is_gemini_native": False,
        "key_hint": "OpenAI API Keys (comma-separated)",
    },
    "Ollama (Local/Free)": {
        "base_url": "http://localhost:11434/v1",
        "default_model": "llama3.2",
        "models": ["llama3.2", "mistral", "deepseek-r1", "phi4"],
        "requires_key": False,
        "is_gemini_native": False,
        "key_hint": "No key required (Runs locally)",
    },
    "OpenRouter": {
        "base_url": "https://openrouter.ai/api/v1",
        "default_model": "deepseek/deepseek-chat",
        "models": ["deepseek/deepseek-chat", "openai/gpt-4o-mini"],
        "requires_key": True,
        "is_gemini_native": False,
        "key_hint": "OpenRouter API Key (sk-or-...)",
    },
}


def load_ai_config() -> dict:
    """Loads saved AI provider and credentials from local JSON config."""
    default_cfg = {
        "provider": "Google Gemini (Auto-Failover)",
        "api_keys": [],
        "active_key_index": 0,
        "auto_switch": True,
        "model": "gemini-3.8-flash",
        "system_prompt": (
            "You are a concise, discreet desktop HUD assistant. "
            "Give clear, direct, and actionable answers without unnecessary preamble or fluff. "
            "Format code cleanly."
        ),
    }
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                default_cfg.update(data)
                # Backward compatibility with single api_key
                if "api_key" in data and not default_cfg.get("api_keys"):
                    default_cfg["api_keys"] = [data["api_key"]]
        except Exception as e:
            logger.error(f"Error loading AI config: {e}")
    return default_cfg


def save_ai_config(cfg: dict):
    """Saves AI config to local JSON file."""
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    except Exception as e:
        logger.error(f"Error saving AI config: {e}")


class AIWorkerThread(QThread):
    """
    Asynchronous background worker that queries the LLM with automatic multi-key failover.
    When one key reaches rate limits, it automatically switches to the backup key seamlessly.
    """

    response_received = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    key_switched = pyqtSignal(int, int, str)  # (new_key_num, total_keys, reason)

    def __init__(self, prompt: str, history: list = None, image_base64: str = None, parent=None):
        super().__init__(parent)
        self.prompt = prompt
        self.history = history or []
        self.image_base64 = image_base64
        self.cfg = load_ai_config()

    def run(self):
        provider = self.cfg.get("provider", "Google Gemini (Auto-Failover)")
        prov_meta = DEFAULT_PROVIDERS.get(provider, DEFAULT_PROVIDERS["Google Gemini (Auto-Failover)"])
        model = self.cfg.get("model", prov_meta.get("default_model", "gemini-3.8-flash")).strip()
        system_prompt = self.cfg.get(
            "system_prompt",
            "You are a concise HUD assistant. Provide direct, compact answers."
        )

        # Retrieve key pool
        keys = self.cfg.get("api_keys", [])
        if not keys and self.cfg.get("api_key"):
            keys = [self.cfg["api_key"]]

        # If no keys and provider requires one, check environment variables
        if prov_meta.get("requires_key", True) and not keys:
            env_key = os.environ.get("GEMINI_API_KEY", "") or os.environ.get("OPENAI_API_KEY", "")
            if env_key:
                keys = [env_key]
            else:
                hint = prov_meta.get("key_hint", "API Key")
                self.error_occurred.emit(
                    f"Missing {hint}!\n\n"
                    f"Please click '⚙️ Setup' below to add your API keys, "
                    f"or switch to 'Ollama (Local/Free)'."
                )
                return

        if not keys and not prov_meta.get("requires_key", True):
            keys = ["no-key-required"]

        total_keys = len(keys)
        start_idx = self.cfg.get("active_key_index", 0) % max(1, total_keys)

        last_error = ""

        # Try keys in rotation starting from the currently active index
        for attempt in range(total_keys):
            curr_idx = (start_idx + attempt) % total_keys
            curr_key = keys[curr_idx].strip()
            if not curr_key:
                continue

            try:
                if prov_meta.get("is_gemini_native", False):
                    # Call native Google Gemini REST API with optional image
                    answer = self._call_gemini_api(
                        curr_key, model, self.prompt, self.history, system_prompt, self.image_base64
                    )
                else:
                    # Call OpenAI-compatible endpoint (OpenAI, Groq, Ollama, OpenRouter)
                    base_url = self.cfg.get("base_url", prov_meta.get("base_url"))
                    answer = self._call_openai_compatible(
                        curr_key, base_url, model, self.prompt, self.history, system_prompt
                    )

                # Success! Check if we switched keys
                if curr_idx != start_idx:
                    self.cfg["active_key_index"] = curr_idx
                    save_ai_config(self.cfg)
                    self.key_switched.emit(curr_idx + 1, total_keys, "Limit reached on previous key")

                self.response_received.emit(answer.strip())
                return

            except Exception as e:
                err_str = str(e)
                last_error = err_str
                err_lower = err_str.lower()
                logger.warning(f"Key #{curr_idx + 1} failed: {err_str}")

                # Detect rate limits, quotas, 429, 503, or temporary exhaustion
                is_rate_limit = (
                    "429" in err_lower
                    or "503" in err_lower
                    or "quota" in err_lower
                    or "rate limit" in err_lower
                    or "resource has been exhausted" in err_lower
                    or "overloaded" in err_lower
                    or "capacity" in err_lower
                )

                if is_rate_limit and attempt < total_keys - 1:
                    next_idx = (curr_idx + 1) % total_keys
                    logger.info(f"Rate limit on Key #{curr_idx + 1}. Auto-switching to Key #{next_idx + 1}...")
                    self.key_switched.emit(next_idx + 1, total_keys, f"Key #{curr_idx + 1} reached limit/quota")
                    continue  # Try next key!
                elif not is_rate_limit and attempt < total_keys - 1:
                    # For connection glitches, also try next key
                    continue

        # All keys failed
        self.error_occurred.emit(
            f"All {total_keys} API keys failed or reached their limit!\n\n"
            f"Last Error: {last_error}\n\n"
            "Please check your API keys in ⚙️ Setup."
        )

    def _call_gemini_api(self, api_key: str, model: str, prompt: str, history: list, system_prompt: str, image_base64: str = None) -> str:
        """Calls Google Gemini v1beta REST API with formatted chat history, optional screenshot, and system prompt."""
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"

        contents = []
        for msg in history[-8:]:
            role = "user" if msg.get("role") == "user" else "model"
            contents.append({
                "role": role,
                "parts": [{"text": msg.get("content", "")}]
            })

        user_parts = []
        if image_base64:
            user_parts.append({
                "inline_data": {
                    "mime_type": "image/jpeg",
                    "data": image_base64
                }
            })
        user_parts.append({"text": prompt})
        contents.append({
            "role": "user",
            "parts": user_parts
        })

        payload = {
            "contents": contents,
            "system_instruction": {
                "parts": [{"text": system_prompt}]
            },
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": 2048,
            }
        }

        resp = requests.post(url, json=payload, timeout=35.0)
        if resp.status_code != 200:
            error_data = resp.json().get("error", {}) if resp.headers.get("content-type", "").startswith("application/json") else {}
            err_msg = error_data.get("message", resp.text)
            raise RuntimeError(f"Gemini API Error (HTTP {resp.status_code}): {err_msg}")

        data = resp.json()
        candidates = data.get("candidates", [])
        if not candidates:
            raise RuntimeError("Gemini returned empty candidates.")

        parts = candidates[0].get("content", {}).get("parts", [])
        if not parts:
            raise RuntimeError("Gemini returned empty parts.")

        full_text = "".join(part.get("text", "") for part in parts if "text" in part)
        return full_text

    def _call_openai_compatible(self, api_key: str, base_url: str, model: str, prompt: str, history: list, system_prompt: str) -> str:
        """Calls standard OpenAI-compatible completions API."""
        import openai
        client = openai.OpenAI(
            api_key=api_key or "no-key",
            base_url=base_url,
            timeout=40.0,
        )

        messages = [{"role": "system", "content": system_prompt}]
        for msg in history[-6:]:
            messages.append(msg)
        messages.append({"role": "user", "content": prompt})

        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.7,
            max_tokens=1500,
        )
        return response.choices[0].message.content
