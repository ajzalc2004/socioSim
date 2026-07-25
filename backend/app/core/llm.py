import os
import json
import requests
import re
import time
import random
import threading

try:
    from json_repair import repair_json
except ImportError:
    repair_json = None

NVIDIA_API_KEY_DEFAULT = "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"
GEMINI_API_KEY_DEFAULT = "AIzaSyBfyijCL0ssyajZLIX5-K6wxKaY2QaPIE8"

# Tier 1: NVIDIA NIM Provider Model Hierarchy
NVIDIA_MODEL_CHAIN = [
    "nvidia/nemotron-3-super-120b-a12b",
    "meta/llama-3.3-70b-instruct",
    "qwen/qwen3-next-80b-a3b-instruct"
]

# Enforce Concurrent Execution Limits (Semaphore = 4)
MAX_CONCURRENT_AGENT_CALLS = 4
NVIDIA_SEMAPHORE = threading.Semaphore(MAX_CONCURRENT_AGENT_CALLS)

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

def call_llm(
    prompt: str,
    system_prompt: str = "You are an AI agent analyzing social policy and economic impacts in India.",
    is_json: bool = False,
    max_retries_per_model: int = 2,
    max_retries: int = None
) -> str:
    """
    Tier 1 & Tier 2 Provider Execution Chain:
    - Tier 1 (Primary): NVIDIA NIM (Nemotron 3 Super -> Llama 3.3 70B -> Qwen 3 80B)
    - Tier 2 (Fallback): Google Gemini (gemini-2.5-flash / gemini-1.5-flash)
    - Tier 3 (Emergency): Handled downstream by returning fallback structure
    """
    if max_retries is not None:
        max_retries_per_model = max_retries
        
    # --- TIER 1: NVIDIA NIM PROVIDERS ---
    nvidia_key = os.getenv("NVIDIA_API_KEY", NVIDIA_API_KEY_DEFAULT)
    if nvidia_key:
        url = "https://integrate.api.nvidia.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {nvidia_key}",
            "Content-Type": "application/json"
        }
        
        for model in NVIDIA_MODEL_CHAIN:
            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.8,
                "top_p": 0.95,
                "max_tokens": 4096,
                "stream": False
            }
            
            if "nemotron" in model.lower():
                payload["chat_template_kwargs"] = {"enable_thinking": True}
                
            if is_json:
                payload["response_format"] = {"type": "json_object"}
                
            for attempt in range(max_retries_per_model):
                status_code = None
                content_result = None
                
                with NVIDIA_SEMAPHORE:
                    try:
                        try:
                            response = requests.post(url, headers=headers, json=payload, timeout=15.0)
                        except requests.exceptions.SSLError:
                            import urllib3
                            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
                            response = requests.post(url, headers=headers, json=payload, timeout=15.0, verify=False)
                            
                        status_code = response.status_code
                        if status_code == 200:
                            res_data = response.json()
                            msg = res_data.get("choices", [{}])[0].get("message", {})
                            content = msg.get("content")
                            if not content or not content.strip():
                                content = msg.get("reasoning_content")
                            if content and content.strip():
                                content_result = content.strip()
                        else:
                            print(f"[NVIDIA WARN] Model '{model}' status {status_code}: {response.text[:150]}")
                    except requests.exceptions.RequestException as e:
                        print(f"[NVIDIA ERROR] Model '{model}' attempt {attempt+1}/{max_retries_per_model} failed: {e}")

                # Process results OUTSIDE the semaphore lock so worker slots are released during sleep/retry
                if content_result:
                    return content_result
                    
                if status_code in (429, 503, 500, 502, 504) or status_code is None:
                    sleep_time = (2 ** attempt) + random.uniform(0.5, 1.5)
                    print(f"[NVIDIA RETRY] Model '{model}' (Attempt {attempt+1}/{max_retries_per_model}). Released semaphore slot, sleeping {sleep_time:.2f}s...")
                    time.sleep(sleep_time)
                else:
                    break

            print(f"[MODEL FAILOVER] Switching from NVIDIA {model} to next provider...")

    # --- TIER 2: GOOGLE GEMINI PROVIDER ---
    gemini_key = os.getenv("GEMINI_API_KEY", GEMINI_API_KEY_DEFAULT)
    if gemini_key:
        print("[TIER 2 FALLBACK] Invoking Google Gemini (gemini-2.5-flash)...")
        # Try OpenAI compatibility endpoint first
        try:
            url = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
            headers = {
                "Authorization": f"Bearer {gemini_key}",
                "Content-Type": "application/json"
            }
            payload = {
                "model": "gemini-2.5-flash",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.7
            }
            if is_json:
                payload["response_format"] = {"type": "json_object"}

            response = requests.post(url, headers=headers, json=payload, timeout=15.0)
            if response.status_code == 200:
                content = response.json()["choices"][0]["message"]["content"]
                if content and content.strip():
                    return content.strip()
        except Exception as e:
            print(f"[GEMINI OPENAI WARN] OpenAI endpoint failed: {e}")

        # Fallback to standard Gemini REST v1beta endpoint
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={gemini_key}"
            headers = {"Content-Type": "application/json"}
            data = {
                "contents": [{"parts": [{"text": f"{system_prompt}\n\n{prompt}"}]}],
                "generationConfig": {"responseMimeType": "application/json" if is_json else "text/plain"}
            }
            response = requests.post(url, headers=headers, json=data, timeout=12)
            if response.status_code == 200:
                return response.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception as e:
            print(f"[GEMINI REST ERROR] Gemini fallback failed: {e}")

    # All API providers failed
    return ""

def _normalize_repaired_json(data: dict) -> dict:
    """
    Helper to extract top-level keys if missing commas caused json_repair to push
    subsequent key-value pairs into a list (e.g. affected_domains: ["Domain", {"impact_strength": 2}]).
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
    Invokes Tier 1 / Tier 2 LLM providers with structured JSON mode and json_repair.
    Falls back to Tier 3 Emergency Mock JSON if all external APIs fail, preventing UI freezes.
    """
    if "strict JSON" not in system_prompt and "JSON" not in system_prompt:
        system_prompt += " Output ONLY valid, strict JSON."

    raw_text = call_llm(prompt, system_prompt, is_json=True)
    if not raw_text:
        # Tier 3 Emergency Mock Response fallback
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
        
    # 2. Advanced json_repair fallback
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
    # Return Tier 3 Emergency Mock Response rather than empty dict
    return dict(EMERGENCY_MOCK_JSON)
