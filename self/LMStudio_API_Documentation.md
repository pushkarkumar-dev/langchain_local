# LMStudio CRUD API — Full Documentation

## Overview

This module (`lg_lmstudio.py`) provides a Python wrapper around **LMStudio's native REST API** (`/api/v1`), covering the complete lifecycle of working with local LLMs:

- **Downloading** models from the catalog or HuggingFace
- **Loading** models into memory for inference
- **Chatting** with loaded models (including stateful multi-turn conversations)
- **Unloading** models to free memory
- **Polling** download progress

It also initialises a **LangChain `ChatOpenAI` client** that connects to LMStudio's OpenAI-compatible endpoint (`/v1`), which is separate from the native API.

---

## Architecture: Two APIs in One File

LMStudio exposes **two distinct API surfaces**:

| API Surface | Base Path | Purpose | Used By |
|---|---|---|---|
| **OpenAI-compatible** | `/v1` | Drop-in OpenAI replacement for inference | LangChain `llm` object |
| **Native LMStudio API** | `/api/v1` | Model management + advanced inference | All CRUD functions |

```
LMStudio Server (localhost:1234)
│
├── /v1/...                  ← OpenAI-compatible (LangChain llm)
│     ├── /chat/completions
│     ├── /embeddings
│     └── /models
│
└── /api/v1/...              ← Native LMStudio API (CRUD functions)
      ├── /chat
      ├── /models             (GET)
      ├── /models/load        (POST)
      ├── /models/unload      (POST)
      ├── /models/download    (POST)
      └── /models/download/status (GET)
```

---

## Configuration

```python
BASE_URL = "http://localhost:1234"
API_V1   = f"{BASE_URL}/api/v1"
HEADERS  = {"Content-Type": "application/json"}
```

### `BASE_URL`
The root address of the running LMStudio server. LMStudio defaults to `http://localhost:1234`. If you change the port in LMStudio's settings, update this single constant and every function will use the new address automatically.

### `API_V1`
Derived from `BASE_URL`. This is the base path prepended to every native API endpoint call. Keeping it as a module-level constant avoids hardcoding the full URL inside each function.

### `HEADERS`
A shared dictionary sent with every HTTP request. `Content-Type: application/json` tells LMStudio to parse request bodies as JSON.

> **Authentication Note:** LMStudio supports optional Bearer token authentication. If you enable it in LMStudio's settings, add `"Authorization": "Bearer <your_token>"` to this `HEADERS` dict.

---

## LangChain Integration

```python
llm = ChatOpenAI(
    base_url=f"{BASE_URL}/v1",
    api_key="lm-studio",
    model="local-model"
)
```

This creates a LangChain `ChatOpenAI` instance pointed at LMStudio's **OpenAI-compatible** endpoint. Since LMStudio doesn't require authentication by default, the `api_key` is set to the placeholder string `"lm-studio"` (any non-empty string works).

**When to use this vs the CRUD functions:**
- Use `llm` for LangChain chains, agents, and pipelines (prompt templates, output parsers, RAG, etc.)
- Use the CRUD functions for model lifecycle management (download, load, unload) and LMStudio-native chat features (stateful conversations, MCP integrations, reasoning control)

---

## CRUD Functions

### CRUD Mapping

| Operation | Function | HTTP Method | Endpoint |
|---|---|---|---|
| **Create** (start download) | `download_model()` | `POST` | `/api/v1/models/download` |
| **Create** (load into memory) | `load_model()` | `POST` | `/api/v1/models/load` |
| **Create** (send message) | `chat()` | `POST` | `/api/v1/chat` |
| **Read** (list all models) | `list_models()` | `GET` | `/api/v1/models` |
| **Read** (download progress) | `get_download_status()` | `GET` | `/api/v1/models/download/status` |
| **Delete** (unload from memory) | `unload_model()` | `POST` | `/api/v1/models/unload` |

---

### `list_models()`

```python
def list_models() -> dict:
```

**Purpose:** Retrieve all models that are downloaded on the local machine, along with their metadata and whether they are currently loaded into memory.

**HTTP Request:**
```
GET http://localhost:1234/api/v1/models
```

**Parameters:** None

**Returns:** `dict` with a `"models"` key containing a list of model objects.

**Response fields per model:**

| Field | Type | Description |
|---|---|---|
| `type` | `str` | `"llm"` or `"embedding"` |
| `key` | `str` | Unique model identifier (e.g. `"google/gemma-4-26b-a4b"`) |
| `display_name` | `str` | Human-readable name |
| `publisher` | `str` | Who published the model |
| `architecture` | `str` | Model architecture (e.g. `"gemma4"`, `"deepseek"`) |
| `quantization` | `dict` | `{"name": "Q4_K_M", "bits_per_weight": 4}` |
| `size_bytes` | `int` | Size of the model on disk in bytes |
| `loaded_instances` | `list` | List of active loaded instances. Empty if not loaded |
| `max_context_length` | `int` | Maximum supported context window |
| `capabilities` | `dict` | Supported features: vision, tool use, reasoning |
| `format` | `str` | File format e.g. `"gguf"` |

**Example usage:**
```python
result = list_models()
for model in result["models"]:
    status = "LOADED" if model["loaded_instances"] else "not loaded"
    print(f"{model['display_name']} ({model['type']}) — {status}")
```

**Example response:**
```json
{
  "models": [
    {
      "type": "llm",
      "key": "google/gemma-4-26b-a4b",
      "display_name": "Gemma 4 26B A4B",
      "publisher": "google",
      "loaded_instances": [
        {"id": "google/gemma-4-26b-a4b", "config": {"context_length": 4096}}
      ],
      "max_context_length": 262144,
      "capabilities": {"vision": true, "trained_for_tool_use": true}
    }
  ]
}
```

---

### `load_model()`

```python
def load_model(
    model: str,
    context_length: int = None,
    flash_attention: bool = None,
    echo_load_config: bool = False,
) -> dict:
```

**Purpose:** Load a downloaded model into GPU/CPU memory so it can serve inference requests. This is required before using a model in `chat()`.

**HTTP Request:**
```
POST http://localhost:1234/api/v1/models/load
```

**Parameters:**

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `model` | `str` | ✅ | — | Model identifier from `list_models()["models"][n]["key"]` |
| `context_length` | `int` | ❌ | Model default | Max number of tokens to keep in context window |
| `flash_attention` | `bool` | ❌ | Model default | Enables Flash Attention — reduces memory usage and improves speed. Only applies to llama.cpp-based models |
| `echo_load_config` | `bool` | ❌ | `False` | When `True`, the response includes the full effective load configuration that was applied |

**How the payload is built:**
Optional parameters are only added to the JSON payload if they are not `None`. This avoids overriding LMStudio's intelligent defaults with unnecessary values.

**Returns:** `dict`

**Response fields:**

| Field | Type | Description |
|---|---|---|
| `type` | `str` | `"llm"` or `"embedding"` |
| `instance_id` | `str` | The loaded instance ID — save this for `chat()` and `unload_model()` |
| `load_time_seconds` | `float` | How long loading took |
| `status` | `str` | Always `"loaded"` on success |
| `load_config` | `dict` | Only present when `echo_load_config=True`. Shows the full configuration applied |

**Example usage:**
```python
result = load_model(
    model="google/gemma-4-26b-a4b",
    context_length=8192,
    flash_attention=True,
    echo_load_config=True
)
print(f"Loaded in {result['load_time_seconds']:.2f}s")
print(f"Instance ID: {result['instance_id']}")
print(f"Effective config: {result.get('load_config')}")
```

**Example response:**
```json
{
  "type": "llm",
  "instance_id": "google/gemma-4-26b-a4b",
  "load_time_seconds": 9.1,
  "status": "loaded",
  "load_config": {
    "context_length": 8192,
    "flash_attention": true,
    "eval_batch_size": 512,
    "offload_kv_cache_to_gpu": true
  }
}
```

**Error:** If the model identifier is wrong or the model is not downloaded, LMStudio returns `400 Bad Request` and `raise_for_status()` will raise a `requests.HTTPError`.

---

### `unload_model()`

```python
def unload_model(instance_id: str) -> dict:
```

**Purpose:** Unload a model from memory (GPU/CPU RAM), freeing up resources. Use this when you are done with a model and want to load a different one or reclaim memory.

**HTTP Request:**
```
POST http://localhost:1234/api/v1/models/unload
```

**Parameters:**

| Parameter | Type | Required | Description |
|---|---|---|---|
| `instance_id` | `str` | ✅ | The `instance_id` returned by `load_model()`, or found in `list_models()` under `loaded_instances[n]["id"]` |

**Returns:** `dict`

**Response fields:**

| Field | Type | Description |
|---|---|---|
| `instance_id` | `str` | Confirms which instance was unloaded |

**Example usage:**
```python
result = unload_model("google/gemma-4-26b-a4b")
print(f"Unloaded: {result['instance_id']}")
```

**Example response:**
```json
{
  "instance_id": "google/gemma-4-26b-a4b"
}
```

**Error:** If the `instance_id` does not correspond to a loaded model, LMStudio returns `404 Not Found`.

---

### `download_model()`

```python
def download_model(model: str, quantization: str = None) -> dict:
```

**Purpose:** Initiate a model download from the LMStudio model catalog or a direct HuggingFace URL. Returns immediately with a `job_id` — the download continues in the background and can be polled using `get_download_status()`.

**HTTP Request:**
```
POST http://localhost:1234/api/v1/models/download
```

**Parameters:**

| Parameter | Type | Required | Description |
|---|---|---|---|
| `model` | `str` | ✅ | Catalog identifier e.g. `"ibm/granite-4-micro"`, or a HuggingFace URL e.g. `"https://huggingface.co/lmstudio-community/gpt-oss-20b-GGUF"` |
| `quantization` | `str` | ❌ | Quantization level e.g. `"Q4_K_M"`, `"Q8_0"`. **Only supported for HuggingFace URLs**, not catalog identifiers |

**Returns:** `dict`

**Response fields:**

| Field | Type | Present When | Description |
|---|---|---|---|
| `job_id` | `str` | Download starts | Unique ID for this download job. Use with `get_download_status()` |
| `status` | `str` | Always | `"downloading"`, `"completed"`, `"failed"`, `"paused"`, or `"already_downloaded"` |
| `total_size_bytes` | `int` | Downloading | Total download size in bytes |
| `started_at` | `str` | Downloading | ISO 8601 timestamp when the download started |
| `completed_at` | `str` | Completed | ISO 8601 timestamp when the download finished |

> **Note:** If the model is already downloaded, `status` will be `"already_downloaded"` and no `job_id` is returned.

**Example usage:**
```python
result = download_model("ibm/granite-4-micro")

if result["status"] == "already_downloaded":
    print("Model already on disk.")
else:
    print(f"Download started. Job ID: {result['job_id']}")
    print(f"Total size: {result['total_size_bytes'] / 1e9:.2f} GB")
```

**Example response:**
```json
{
  "job_id": "job_493c7c9ded",
  "status": "downloading",
  "total_size_bytes": 2279145003,
  "started_at": "2025-10-03T15:33:23.496Z"
}
```

---

### `get_download_status()`

```python
def get_download_status(job_id: str) -> dict:
```

**Purpose:** Poll the status of a background model download job. Call this repeatedly after `download_model()` to track progress until `status` is `"completed"` or `"failed"`.

**HTTP Request:**
```
GET http://localhost:1234/api/v1/models/download/status?job_id=<job_id>
```

**Parameters:**

| Parameter | Type | Required | Description |
|---|---|---|---|
| `job_id` | `str` | ✅ | The `job_id` returned by `download_model()` |

**Returns:** `dict`

**Response fields:**

| Field | Type | Description |
|---|---|---|
| `status` | `str` | `"downloading"`, `"paused"`, `"completed"`, or `"failed"` |
| `job_id` | `str` | The job identifier |
| `completed_at` | `str` | ISO 8601 timestamp. Present only when `status` is `"completed"` |

**Example usage — polling loop:**
```python
import time

result = download_model("ibm/granite-4-micro")
job_id = result.get("job_id")

if job_id:
    while True:
        status = get_download_status(job_id)
        print(f"Status: {status['status']}")
        if status["status"] in ("completed", "failed"):
            break
        time.sleep(3)
```

**Example response (in progress):**
```json
{
  "job_id": "job_493c7c9ded",
  "status": "downloading"
}
```

**Example response (completed):**
```json
{
  "job_id": "job_493c7c9ded",
  "status": "completed",
  "completed_at": "2025-10-03T15:41:10.000Z"
}
```

---

### `chat()`

```python
def chat(
    model: str,
    input: str,
    system_prompt: str = None,
    temperature: float = None,
    max_output_tokens: int = None,
    stream: bool = False,
    store: bool = True,
    previous_response_id: str = None,
) -> dict:
```

**Purpose:** Send a message to a loaded model and receive a response. This is LMStudio's **native chat endpoint** — more capable than the OpenAI-compatible endpoint because it supports stateful conversations, reasoning control, and MCP integrations.

**HTTP Request:**
```
POST http://localhost:1234/api/v1/chat
```

**Parameters:**

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `model` | `str` | ✅ | — | The model identifier. Must match a currently loaded model's `instance_id` |
| `input` | `str` | ✅ | — | The user's message to the model |
| `system_prompt` | `str` | ❌ | `None` | Instructions that set the model's role or behaviour e.g. `"You are a helpful coding assistant"` |
| `temperature` | `float` | ❌ | Model default | Controls randomness. `0.0` = fully deterministic, `1.0` = most creative. Range: `[0, 1]` |
| `max_output_tokens` | `int` | ❌ | Model default | Hard cap on the number of tokens the model will generate |
| `stream` | `bool` | ❌ | `False` | If `True`, response is streamed via Server-Sent Events (SSE). Note: `response.json()` will not work for streaming — requires SSE parsing |
| `store` | `bool` | ❌ | `True` | If `True`, LMStudio stores the conversation and returns a `response_id` that enables stateful follow-up turns |
| `previous_response_id` | `str` | ❌ | `None` | Pass the `response_id` from a prior `chat()` call to continue that conversation thread. Starts with `"resp_"` |

**How the payload is built:**
Only `model`, `input`, `stream`, and `store` are always included. All other parameters are conditionally added only when they are not `None`, preserving LMStudio's intelligent per-model defaults.

**Returns:** `dict`

**Response fields:**

| Field | Type | Description |
|---|---|---|
| `model_instance_id` | `str` | Which loaded instance generated the response |
| `output` | `list` | Array of output items. Each item has a `type` field |
| `stats` | `dict` | Token counts and performance metrics |
| `response_id` | `str` | Conversation ID starting with `"resp_"`. Present when `store=True`. Pass to `previous_response_id` in the next call |

**Output item types:**

| `type` | Fields | Description |
|---|---|---|
| `"message"` | `content: str` | The model's text response |
| `"reasoning"` | `content: str` | Internal reasoning trace (reasoning models only) |
| `"tool_call"` | `tool`, `arguments`, `output`, `provider_info` | A tool/MCP call the model made |
| `"invalid_tool_call"` | `reason`, `tool_name` | A tool call the model attempted but failed |

**Stats fields:**

| Field | Type | Description |
|---|---|---|
| `input_tokens` | `int` | Total input tokens (includes history, system prompt, tool definitions) |
| `total_output_tokens` | `int` | Total tokens generated |
| `reasoning_output_tokens` | `int` | Tokens used for internal reasoning |
| `tokens_per_second` | `float` | Generation speed |
| `time_to_first_token_seconds` | `float` | Latency before first token was produced |
| `model_load_time_seconds` | `float` | Only present if the model had to be auto-loaded for this request |

**Example — single turn:**
```python
result = chat(
    model="google/gemma-4-26b-a4b",
    input="Explain recursion in Python",
    system_prompt="You are a concise Python tutor.",
    temperature=0.3,
    max_output_tokens=512
)

for item in result["output"]:
    if item["type"] == "message":
        print(item["content"])

print(f"\nTokens used: {result['stats']['total_output_tokens']}")
print(f"Speed: {result['stats']['tokens_per_second']:.1f} tok/s")
```

**Example — multi-turn stateful conversation:**
```python
r1 = chat("google/gemma-4-26b-a4b", "What is a decorator in Python?")
response_id = r1["response_id"]

r2 = chat(
    "google/gemma-4-26b-a4b",
    "Can you give me a practical example?",
    previous_response_id=response_id
)

r3 = chat(
    "google/gemma-4-26b-a4b",
    "Now show me how to stack two decorators",
    previous_response_id=r2["response_id"]
)
```

**Example response:**
```json
{
  "model_instance_id": "google/gemma-4-26b-a4b",
  "output": [
    {
      "type": "message",
      "content": "Recursion is when a function calls itself..."
    }
  ],
  "stats": {
    "input_tokens": 42,
    "total_output_tokens": 198,
    "reasoning_output_tokens": 0,
    "tokens_per_second": 31.4,
    "time_to_first_token_seconds": 0.82
  },
  "response_id": "resp_4ef013eba0def1ed23f19dde72b67974c579113f"
}
```

---

## Error Handling

Every function calls `response.raise_for_status()` immediately after the HTTP call. This means:

| HTTP Status | Exception Raised | Common Cause |
|---|---|---|
| `400 Bad Request` | `requests.HTTPError` | Invalid model ID, bad parameters |
| `404 Not Found` | `requests.HTTPError` | Model not loaded, unknown `instance_id` or `job_id` |
| `500 Internal Server Error` | `requests.HTTPError` | LMStudio crashed or ran out of memory |
| Connection error | `requests.ConnectionError` | LMStudio is not running |

**Recommended error handling pattern:**
```python
import requests

try:
    result = load_model("google/gemma-4-26b-a4b")
except requests.ConnectionError:
    print("LMStudio is not running. Start it and try again.")
except requests.HTTPError as e:
    print(f"API error {e.response.status_code}: {e.response.text}")
```

---

## Complete Lifecycle Example

```python
import time
import requests

# Step 1: Download the model (if not already present)
dl = download_model("ibm/granite-4-micro")
if dl.get("job_id"):
    while True:
        s = get_download_status(dl["job_id"])
        if s["status"] in ("completed", "failed"):
            break
        time.sleep(3)

# Step 2: Load the model into memory
load_result = load_model(
    "ibm/granite-4-micro",
    context_length=4096,
    flash_attention=True
)
instance_id = load_result["instance_id"]

# Step 3: Chat (single turn)
reply = chat(instance_id, "What are the key features of Python?")
print(reply["output"][0]["content"])

# Step 4: Continue the conversation (multi-turn)
followup = chat(
    instance_id,
    "Compare it to JavaScript",
    previous_response_id=reply["response_id"]
)
print(followup["output"][0]["content"])

# Step 5: Unload the model when done
unload_model(instance_id)
```

---

## OpenAI-Compatible vs Native API — When to Use Which

| Use case | Use |
|---|---|
| LangChain chains, agents, RAG pipelines | `llm` (LangChain `ChatOpenAI`) |
| Simple chat completions | `llm` or `chat()` |
| Stateful multi-turn conversations | `chat()` with `previous_response_id` |
| Model download, load, unload | `download_model()`, `load_model()`, `unload_model()` |
| MCP tool integrations | `chat()` with `integrations` param (extend as needed) |
| Reasoning models (DeepSeek, etc.) | `chat()` — supports `reasoning` param natively |
| Streaming responses | `chat(stream=True)` — requires SSE parsing (not `response.json()`) |
