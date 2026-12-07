from tutor.application.oral_exercise import parse_exercise


def test_parse_exercise_accepts_gemini_json_code_fence() -> None:
    exercise = parse_exercise(
        '''```json
{"objective":"backend interview","expected_text":"I design APIs.","next_step":"Read it aloud."}
```'''
    )

    assert exercise.objective == "backend interview"
    assert exercise.expected_text == "I design APIs."
    assert exercise.next_step == "Read it aloud."
