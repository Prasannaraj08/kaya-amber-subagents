"""Gemini LLM Client with Structured Output, Backoff Retries, and Metrics Tracking.

Enforces:
- Rule 7: structured output mode, temperature <= 0.2, retries with backoff,
  per-run cost and latency logged to runs/metrics.jsonl.
- Mock LLM mode for deterministic, hermetic offline testing.
"""

import os
import time
from typing import Any, Literal, TypeVar, get_args, get_origin

from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()

from src.common.metrics import MetricsTracker
from src.common.schema import RunMetrics

T = TypeVar("T", bound=BaseModel)


class GeminiClient:
    """Wrapper around Gemini SDK with structured output enforcement and resilience."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "gemini-2.5-flash",
        temperature: float = 0.1,
        mock_mode: bool | None = None,
        max_retries: int = 3,
        metrics_file: str = "runs/metrics.jsonl",
    ):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model = os.getenv("GEMINI_MODEL", model)
        # Enforce Rule 7: temperature <= 0.2
        self.temperature = min(temperature, 0.2)
        self.max_retries = max_retries
        self.tracker = MetricsTracker(metrics_file=metrics_file)

        # Mock mode activated if explicitly requested, via env var, or if no API key is set
        if mock_mode is not None:
            self.mock_mode = mock_mode
        else:
            self.mock_mode = os.getenv("MOCK_LLM", "").lower() in ("true", "1") or not self.api_key

        self._mock_responses: dict[str, Any] = {}
        self._client = None
        if not self.mock_mode and self.api_key:
            try:
                from google import genai

                self._client = genai.Client(
                    api_key=self.api_key,
                    http_options={"api_version": "v1beta"},
                )
            except ImportError:
                # Fallback to mock mode if google-genai is not yet installed in local environment
                self.mock_mode = True

    def register_mock_response(self, prompt_substring: str, response: BaseModel) -> None:
        """Register a fixture response for mock testing."""
        self._mock_responses[prompt_substring] = response

    def generate_structured(
        self,
        prompt: str,
        response_schema: type[T],
        system_instruction: str | None = None,
        run_id: str | None = None,
        agent: str | None = None,
    ) -> tuple[T, RunMetrics]:
        """Generate structured response validated against a Pydantic schema.

        Returns:
            Tuple of (parsed_pydantic_object, run_metrics)
        """
        self.tracker.start(model=self.model)

        if self.mock_mode:
            return self._generate_mock(
                prompt=prompt,
                response_schema=response_schema,
                run_id=run_id,
                agent=agent,
            )

        # Real Google GenAI Call with Exponential Backoff
        last_error = None
        delay = 1.0

        for attempt in range(self.max_retries):
            try:
                from google.genai import types

                config = types.GenerateContentConfig(
                    temperature=self.temperature,
                    response_mime_type="application/json",
                    response_schema=response_schema,
                    system_instruction=system_instruction,
                )

                response = self._client.models.generate_content(
                    model=self.model,
                    contents=prompt,
                    config=config,
                )

                tokens_in = (
                    response.usage_metadata.prompt_token_count
                    if response.usage_metadata
                    else len(prompt) // 4
                )
                tokens_out = (
                    response.usage_metadata.candidates_token_count
                    if response.usage_metadata
                    else len(response.text) // 4
                )

                metrics = self.tracker.finish(
                    tokens_in=tokens_in,
                    tokens_out=tokens_out,
                    run_id=run_id,
                    agent=agent,
                )

                parsed_result = response_schema.model_validate_json(response.text)
                return parsed_result, metrics

            except Exception as e:  # noqa: BLE001
                last_error = e
                if attempt < self.max_retries - 1:
                    time.sleep(delay)
                    delay *= 2.0

        # If all retries fail, finish timing and re-raise
        metrics = self.tracker.finish(tokens_in=0, tokens_out=0, run_id=run_id, agent=agent)
        raise RuntimeError(
            f"Gemini API generation failed after {self.max_retries} attempts: {last_error}"
        ) from last_error

    def _generate_mock(
        self,
        prompt: str,
        response_schema: type[T],
        run_id: str | None = None,
        agent: str | None = None,
    ) -> tuple[T, RunMetrics]:
        """Produce deterministic mock output for tests and offline builds."""
        # Check registered mock fixtures first
        for key, mock_obj in self._mock_responses.items():
            if key in prompt:
                metrics = self.tracker.finish(
                    tokens_in=len(prompt) // 4,
                    tokens_out=150,
                    run_id=run_id,
                    agent=agent,
                )
                if isinstance(mock_obj, response_schema):
                    return mock_obj, metrics
                elif isinstance(mock_obj, dict):
                    return response_schema.model_validate(mock_obj), metrics

        # Fallback to schema default or mock construction
        dummy_data: dict[str, Any] = {}
        for field_name, field_info in response_schema.model_fields.items():
            field_type = field_info.annotation
            origin = get_origin(field_type)
            if origin is Literal:
                args = get_args(field_type)
                dummy_data[field_name] = args[0] if args else "mock_literal"
            elif field_type == str:
                dummy_data[field_name] = f"mock_{field_name}"
            elif field_type == float:
                dummy_data[field_name] = 0.95
            elif field_type == int:
                dummy_data[field_name] = 1
            elif field_type == bool:
                dummy_data[field_name] = False
            elif origin == list:
                dummy_data[field_name] = []
            else:
                dummy_data[field_name] = None

        metrics = self.tracker.finish(
            tokens_in=len(prompt) // 4,
            tokens_out=50,
            run_id=run_id,
            agent=agent,
        )
        try:
            return response_schema.model_validate(dummy_data), metrics
        except Exception:  # noqa: BLE001
            # If default dict fails schema validation, raise informative error
            raise ValueError(
                f"MockLLM could not auto-generate valid instance of {response_schema.__name__}. "
                "Register a fixture using client.register_mock_response(key, fixture)."
            )
