from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
import requests

BASE_URL = "http://localhost:1234"
API_V1 = f"{BASE_URL}/api/v1"
HEADERS = {
    "Content-Type": "application/json",
}

llm = ChatOpenAI(
    base_url=f"{BASE_URL}/v1",
    api_key="lm-studio",
    model="local-model"
)


def list_models() -> dict:
    response = requests.get(f"{API_V1}/models", headers=HEADERS)
    response.raise_for_status()
    return response.json()


def load_model(
    model: str,
    context_length: int = None,
    flash_attention: bool = None,
    echo_load_config: bool = False,
) -> dict:
    payload = {"model": model, "echo_load_config": echo_load_config}
    if context_length is not None:
        payload["context_length"] = context_length
    if flash_attention is not None:
        payload["flash_attention"] = flash_attention
    response = requests.post(f"{API_V1}/models/load", headers=HEADERS, json=payload)
    response.raise_for_status()
    return response.json()


def unload_model(instance_id: str) -> dict:
    payload = {"instance_id": instance_id}
    response = requests.post(f"{API_V1}/models/unload", headers=HEADERS, json=payload)
    response.raise_for_status()
    return response.json()


def download_model(model: str, quantization: str = None) -> dict:
    payload = {"model": model}
    if quantization is not None:
        payload["quantization"] = quantization
    response = requests.post(f"{API_V1}/models/download", headers=HEADERS, json=payload)
    response.raise_for_status()
    return response.json()


def get_download_status(job_id: str) -> dict:
    response = requests.get(
        f"{API_V1}/models/download/status",
        headers=HEADERS,
        params={"job_id": job_id},
    )
    response.raise_for_status()
    return response.json()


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
    payload = {"model": model, "input": input, "stream": stream, "store": store}
    if system_prompt is not None:
        payload["system_prompt"] = system_prompt
    if temperature is not None:
        payload["temperature"] = temperature
    if max_output_tokens is not None:
        payload["max_output_tokens"] = max_output_tokens
    if previous_response_id is not None:
        payload["previous_response_id"] = previous_response_id
    response = requests.post(f"{API_V1}/chat", headers=HEADERS, json=payload)
    response.raise_for_status()
    return response.json()

