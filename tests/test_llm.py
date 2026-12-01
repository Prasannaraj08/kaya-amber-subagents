"""Unit tests for GeminiClient and structured output in mock mode."""

from pydantic import BaseModel

from src.common.llm import GeminiClient


class DummyExtraction(BaseModel):
    item_name: str
    price: float
    confidence: float


def test_gemini_client_temperature_cap():
    # Enforces Rule 7: temperature <= 0.2
    client = GeminiClient(temperature=0.8, mock_mode=True)
    assert client.temperature <= 0.20


def test_mock_llm_structured_generation(tmp_path):
    metrics_file = str(tmp_path / "metrics.jsonl")
    client = GeminiClient(mock_mode=True, metrics_file=metrics_file)

    fixture = DummyExtraction(item_name="Switchboard 480V", price=45000.0, confidence=0.98)
    client.register_mock_response("switchboard", fixture)

    result, metrics = client.generate_structured(
        prompt="Extract details for switchboard",
        response_schema=DummyExtraction,
        run_id="test-run-123",
        agent="spec_compliance",
    )

    assert result.item_name == "Switchboard 480V"
    assert result.price == 45000.0
    assert result.confidence == 0.98
    assert metrics.model == client.model
    assert metrics.latency_s >= 0.0
