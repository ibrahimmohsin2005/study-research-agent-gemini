from study_agent.utils import extract_json_object, slugify


def test_extract_json_object_from_fenced_block() -> None:
    text = 'Answer\n```json\n{"value": 1, "items": ["a"]}\n```'
    payload = extract_json_object(text)
    assert payload["value"] == 1
    assert payload["items"] == ["a"]


def test_slugify_removes_symbols() -> None:
    assert slugify("AI Project: Week #1") == "ai-project-week-1"
