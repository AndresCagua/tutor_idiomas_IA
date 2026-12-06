import pytest

from tutor.application.interview_use_cases import (
    EvaluateInterviewAnswer,
    GenerateInterviewScenario,
)
from tutor.application.practice_use_cases import InvalidModelOutput
from tutor.domain.interview import InterviewScenario


class FakeGateway:
    def __init__(self, response: str) -> None:
        self.response = response

    async def generate_reply(self, prompt: str) -> str:
        return self.response


@pytest.mark.asyncio
async def test_generates_explicit_interview_scenario_and_checklist() -> None:
    gateway = FakeGateway(
        '{"role":"backend","level":"B2","title":"API review",'
        '"prompt":"Explain how you would design a rate limiter.",'
        '"checklist":["states trade-offs","mentions failure modes"]}'
    )
    result = await GenerateInterviewScenario(gateway).execute("backend", "B2")
    assert result.checklist == ["states trade-offs", "mentions failure modes"]
    assert result.prompt.startswith("Explain")


@pytest.mark.asyncio
async def test_rejects_malformed_or_oversized_model_scenario() -> None:
    with pytest.raises(InvalidModelOutput):
        await GenerateInterviewScenario(FakeGateway('{"role":"backend"}')).execute("backend", "B2")
    oversized = "x" * 4_001
    with pytest.raises(InvalidModelOutput):
        await GenerateInterviewScenario(
            FakeGateway(
                '{"role":"backend","level":"B2","title":"t","prompt":"'
                + oversized
                + '","checklist":["criterion"]}'
            )
        ).execute("backend", "B2")


@pytest.mark.asyncio
async def test_evaluates_answer_with_one_result_per_checklist_item() -> None:
    scenario = InterviewScenario("backend", "B2", "API", "Design an API", ["trade-offs"])
    result = await EvaluateInterviewAnswer(
        FakeGateway('{"score":80,"feedback":"Clear answer.","checklist_results":[true]}')
    ).execute(scenario, "I would document the trade-offs.")
    assert result.score == 80
    assert result.checklist_results == [True]
