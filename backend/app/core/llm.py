import os
import json
import requests
import re
import time
import random
import threading
import hashlib
import logging

logger = logging.getLogger(__name__)

try:
    from dotenv import load_dotenv
    load_dotenv(override=True)
except ImportError:
    pass

try:
    from json_repair import repair_json
except ImportError:
    repair_json = None

GEMINI_API_KEY_DEFAULT = os.getenv("GEMINI_API_KEY", "")
OLLAMA_BASE_URL_DEFAULT = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL_DEFAULT = os.getenv("OLLAMA_MODEL", "qwen3:8b")

# Asymmetric Concurrency Throttling (Paced requests to stay under 15 RPM free tier ceiling)
GEMINI_SEMAPHORE = threading.Semaphore(2)   # Cloud concurrency limit (2 parallel calls)
OLLAMA_SEMAPHORE = threading.Semaphore(1)   # Strict sequential GPU queue (1 parallel call)

# Deterministic In-Memory Response Cache
RESPONSE_CACHE = {}
CACHE_LOCK = threading.Lock()

def get_cache_key(prompt: str, system_prompt: str) -> str:
    combined = f"{system_prompt}|||{prompt}"
    return hashlib.md5(combined.encode("utf-8")).hexdigest()

def get_cached_response(key: str) -> str:
    with CACHE_LOCK:
        return RESPONSE_CACHE.get(key, "")

def set_cached_response(key: str, response: str):
    if response and response.strip():
        with CACHE_LOCK:
            RESPONSE_CACHE[key] = response

# Circuit Breaker Pattern for Primary Cloud Provider
class CircuitBreaker:
    def __init__(self, failure_threshold=3, recovery_time=120):
        self.failure_threshold = failure_threshold
        self.recovery_time = recovery_time
        self.failure_count = 0
        self.state = "CLOSED"  # CLOSED (normal), OPEN (tripped), HALF-OPEN (testing)
        self.last_failure_time = 0
        self._lock = threading.Lock()

    def record_failure(self):
        with self._lock:
            self.failure_count += 1
            self.last_failure_time = time.time()
            if self.failure_count >= self.failure_threshold:
                if self.state != "OPEN":
                    print(f"[CIRCUIT BREAKER] Primary Gemini provider tripped ({self.failure_count} consecutive failures)! Routing directly to Local Ollama (qwen3:8b).")
                self.state = "OPEN"

    def record_success(self):
        with self._lock:
            self.failure_count = 0
            self.state = "CLOSED"

    def is_available(self):
        with self._lock:
            if self.state == "OPEN":
                if time.time() - self.last_failure_time > self.recovery_time:
                    self.state = "HALF-OPEN"
                    return True
                return False
            return True

gemini_breaker = CircuitBreaker(failure_threshold=3, recovery_time=120)
circuit_breaker = gemini_breaker

# Tier 3 Emergency Fallback JSON (Prevents UI freeze if all APIs fail)
EMERGENCY_MOCK_JSON = {
    "policy_type": "General",
    "direct_impact": "Indirectly",
    "affected_domains": ["Daily Routine"],
    "impact_strength": 2,
    "opinion": "Evaluating community and policy impact based on local observations.",
    "action": "Following daily routine while monitoring updates.",
    "sentiment_change": 0.0,
    "approval": 50.0
}

def call_ollama(
    prompt: str,
    system_prompt: str,
    is_json: bool = False,
    timeout: float = 45.0
) -> str:
    """
    Invokes local LLM provider via Ollama (ollama run qwen3:8b).
    Applies Provider-Specific Prompt Adaptation for 8B models.
    """
    base_url = os.getenv("OLLAMA_BASE_URL", OLLAMA_BASE_URL_DEFAULT).rstrip("/")
    model = os.getenv("OLLAMA_MODEL", OLLAMA_MODEL_DEFAULT)
    req_timeout = (1.5, float(timeout)) if isinstance(timeout, (int, float)) else timeout

    # Provider-Specific Prompt Adaptation: Inject constraints for 8B model stability
    adapted_sys_prompt = system_prompt
    if any(m in OLLAMA_MODEL_DEFAULT.lower() for m in ["8b", "llama3", "qwen"]):
        if "candid" not in adapted_sys_prompt:
            adapted_sys_prompt += " Be concise, candid, and direct. Avoid generic corporate buzzwords or sterile AI neutrality."

    with OLLAMA_SEMAPHORE:
        # 1. OpenAI compatibility endpoint
        try:
            url = f"{base_url}/v1/chat/completions"
            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": adapted_sys_prompt},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.7
            }
            if is_json:
                payload["response_format"] = {"type": "json_object"}

            response = requests.post(url, json=payload, timeout=req_timeout)
            if response.status_code == 200:
                content = response.json().get("choices", [{}])[0].get("message", {}).get("content")
                if content and content.strip():
                    return content.strip()
        except Exception:
            pass

        # 2. Native Ollama Chat API (/api/chat)
        try:
            url = f"{base_url}/api/chat"
            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": adapted_sys_prompt},
                    {"role": "user", "content": prompt}
                ],
                "stream": False
            }
            if is_json:
                payload["format"] = "json"

            response = requests.post(url, json=payload, timeout=req_timeout)
            if response.status_code == 200:
                content = response.json().get("message", {}).get("content")
                if content and content.strip():
                    return content.strip()
        except Exception:
            pass

        # 3. Native Ollama Generate API (/api/generate)
        try:
            url = f"{base_url}/api/generate"
            payload = {
                "model": model,
                "system": adapted_sys_prompt,
                "prompt": prompt,
                "stream": False
            }
            if is_json:
                payload["format"] = "json"

            response = requests.post(url, json=payload, timeout=req_timeout)
            if response.status_code == 200:
                content = response.json().get("response")
                if content and content.strip():
                    return content.strip()
        except Exception:
            pass

    return ""

def call_gemini(
    prompt: str,
    system_prompt: str,
    is_json: bool = False,
    timeout: float = 8.0,
    max_retries: int = 2
) -> str:
    """
    Invokes Google Gemini provider using Gemini 3.5 Flash Lite (gemini-3.5-flash-lite).
    Includes 1.5s rate pacing delay under GEMINI_SEMAPHORE to stay within 15 RPM limits.
    Fails fast after 8.0s timeout and triggers circuit breaker failover to local Ollama.
    """
    gemini_key = os.getenv("GEMINI_API_KEY", GEMINI_API_KEY_DEFAULT)
    if not gemini_key:
        return ""

    # Primary high-throughput model: Gemini 3.5 Flash Lite
    gemini_models = ["gemini-3.5-flash-lite", "gemini-2.5-flash", "gemini-3.6-flash"]

    with GEMINI_SEMAPHORE:
        # Pacing delay: 1.5s pause guarantees max ~10-12 requests per minute hit Google
        time.sleep(1.5)

        for model_name in gemini_models:
            for attempt in range(max_retries):
                # 1. OpenAI compatibility endpoint
                try:
                    url = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
                    headers = {
                        "Authorization": f"Bearer {gemini_key}",
                        "Content-Type": "application/json"
                    }
                    payload = {
                        "model": model_name,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.7
                    }
                    if is_json:
                        payload["response_format"] = {"type": "json_object"}

                    response = requests.post(url, headers=headers, json=payload, timeout=timeout)
                    if response.status_code == 200:
                        content = response.json().get("choices", [{}])[0].get("message", {}).get("content")
                        if content and content.strip():
                            return content.strip()
                    elif response.status_code == 503 or "high demand" in response.text.lower():
                        wait_time = 2.0 * (attempt + 1) + random.uniform(0.5, 1.5)
                        print(f"[GEMINI 503 DEMAND SPIKE] Model {model_name} overloaded. Retrying in {wait_time:.1f}s...")
                        time.sleep(wait_time)
                        continue
                    else:
                        print(f"[GEMINI CALL FAILED] Model: {model_name} | Status: {response.status_code} | Details: {response.text[:200]}")
                        response.raise_for_status()
                except (requests.exceptions.Timeout, requests.exceptions.ReadTimeout, requests.exceptions.HTTPError) as e:
                    logger.warning(f"[CIRCUIT BREAKER] Cloud failed ({type(e).__name__}). Tripping to local Ollama fallback.")
                    circuit_breaker.record_failure()
                    return call_ollama(prompt, system_prompt, is_json=is_json)
                except Exception as e:
                    print(f"[GEMINI CALL EXCEPTION] Model: {model_name} | Exception: {type(e).__name__}: {e}")

                # 2. Standard Gemini REST v1beta endpoint fallback
                try:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={gemini_key}"
                    headers = {"Content-Type": "application/json"}
                    data = {
                        "contents": [{"parts": [{"text": f"{system_prompt}\n\n{prompt}"}]}],
                        "generationConfig": {"responseMimeType": "application/json" if is_json else "text/plain"}
                    }
                    response = requests.post(url, headers=headers, json=data, timeout=timeout)
                    if response.status_code == 200:
                        return response.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                    elif response.status_code == 503 or "high demand" in response.text.lower():
                        wait_time = 2.0 * (attempt + 1) + random.uniform(0.5, 1.5)
                        print(f"[GEMINI 503 DEMAND SPIKE] REST Model {model_name} overloaded. Retrying in {wait_time:.1f}s...")
                        time.sleep(wait_time)
                        continue
                    else:
                        print(f"[GEMINI REST FAILED] Model: {model_name} | Status: {response.status_code} | Details: {response.text[:200]}")
                        response.raise_for_status()
                except (requests.exceptions.Timeout, requests.exceptions.ReadTimeout, requests.exceptions.HTTPError) as e:
                    logger.warning(f"[CIRCUIT BREAKER] Cloud failed ({type(e).__name__}). Tripping to local Ollama fallback.")
                    circuit_breaker.record_failure()
                    return call_ollama(prompt, system_prompt, is_json=is_json)
                except Exception as e:
                    print(f"[GEMINI REST EXCEPTION] Model: {model_name} | Exception: {type(e).__name__}: {e}")

    return ""

def call_llm(
    prompt: str,
    system_prompt: str = "You are an AI agent analyzing social policy and economic impacts in India.",
    is_json: bool = False,
    max_retries_per_model: int = 2,
    max_retries: int = None
) -> str:
    """
    Production LLM Execution Chain:
    - In-Memory Cache Lookup
    - Circuit Breaker Checked Primary: Google Gemini Workhorse Tiers (gemini-3.5-flash-lite / gemini-2.5-flash / gemini-3.6-flash)
    - Secondary: Local LLM Ollama (qwen3:8b)
    - Emergency Fallback: Graceful Mock Handling
    """
    # 1. Deterministic Cache Lookup
    cache_key = get_cache_key(prompt, system_prompt)
    cached_val = get_cached_response(cache_key)
    if cached_val:
        return cached_val

    # 2. Try Primary Provider: Google Gemini (if Circuit Breaker is CLOSED / HALF-OPEN)
    if circuit_breaker.is_available():
        try:
            res_gemini = call_gemini(prompt, system_prompt, is_json=is_json, timeout=8.0)
            if res_gemini:
                circuit_breaker.record_success()
                set_cached_response(cache_key, res_gemini)
                return res_gemini
            else:
                circuit_breaker.record_failure()
        except (requests.exceptions.Timeout, requests.exceptions.ReadTimeout, requests.exceptions.HTTPError) as e:
            logger.warning(f"[CIRCUIT BREAKER] Cloud failed ({type(e).__name__}). Tripping to local Ollama fallback.")
            circuit_breaker.record_failure()
            return call_ollama(prompt, system_prompt, is_json=is_json)
    else:
        logger.info("[CIRCUIT BREAKER] Bypassing Gemini API (Circuit OPEN) -> Routing directly to Local Qwen3 (qwen3:8b).")

    # 3. Try Secondary Provider: Local Ollama (qwen3:8b)
    res_ollama = call_ollama(prompt, system_prompt, is_json=is_json)
    if res_ollama:
        set_cached_response(cache_key, res_ollama)
        return res_ollama

    # All API providers failed
    return ""

def _normalize_repaired_json(data: dict) -> dict:
    """
    Helper to extract top-level keys if missing commas caused json_repair to push
    subsequent key-value pairs into a list.
    """
    normalized = {}
    for key, value in data.items():
        if isinstance(value, list):
            clean_list = []
            for item in value:
                if isinstance(item, dict):
                    for sub_k, sub_v in item.items():
                        normalized[sub_k] = sub_v
                else:
                    clean_list.append(item)
            normalized[key] = clean_list
        else:
            normalized[key] = value
    return normalized

def call_llm_json(prompt: str, system_prompt: str = "You are a public policy analysis agent.") -> dict:
    """
    Invokes Tier 1 / Tier 2 LLM providers with structured JSON mode and automated json_repair.
    Falls back to Tier 3 Emergency Mock JSON if all external APIs fail, preventing UI freezes.
    """
    if "strict JSON" not in system_prompt and "JSON" not in system_prompt:
        system_prompt += " Output ONLY valid, strict JSON."

    raw_text = call_llm(prompt, system_prompt, is_json=True)
    if not raw_text:
        return dict(EMERGENCY_MOCK_JSON)
        
    # Clean markdown triple backticks (```json ... ``` or ``` ...)
    cleaned = re.sub(r"^```(?:json)?\s*", "", raw_text, flags=re.MULTILINE)
    cleaned = re.sub(r"\s*```$", "", cleaned, flags=re.MULTILINE).strip()
    
    # 1. Standard json.loads attempt
    try:
        data = json.loads(cleaned)
        if isinstance(data, dict):
            return data
        elif isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
            return data[0]
    except Exception:
        pass
        
    # 2. Automated json_repair fallback
    if repair_json is not None:
        try:
            repaired_obj = repair_json(cleaned, return_objects=True)
            if isinstance(repaired_obj, dict):
                return _normalize_repaired_json(repaired_obj)
            elif isinstance(repaired_obj, list) and len(repaired_obj) > 0:
                merged = {}
                for item in repaired_obj:
                    if isinstance(item, dict):
                        merged.update(item)
                if merged:
                    return _normalize_repaired_json(merged)
        except Exception as e:
            print(f"[JSON REPAIR WARNING] json_repair object parsing failed: {e}")

    # 3. Regex fallback: extract between first { and last }
    match = re.search(r"(\{.*\})", cleaned, re.DOTALL)
    if match:
        extracted = match.group(1)
        try:
            return json.loads(extracted)
        except Exception:
            if repair_json is not None:
                try:
                    repaired_obj = repair_json(extracted, return_objects=True)
                    if isinstance(repaired_obj, dict):
                        return _normalize_repaired_json(repaired_obj)
                except Exception:
                    pass

    print(f"[JSON PARSE ERROR] Could not parse JSON from LLM response:\nRaw output snippet: {raw_text[:250]}")
    return dict(EMERGENCY_MOCK_JSON)
