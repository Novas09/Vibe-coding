import pytest

from process_autopsy_analyzer.parser import parse_dsl


@pytest.mark.parametrize(
    "text,expected_count",
    [
        ("Step A | Role | 10 | 5 | 1 | 2 | 3", 1),
        ("\n\nStep A | Role | 10 | 5 | 1 | 2 | 3\n", 1),
        (
            "Step A | Role | 10 | 5 | 1 | 2 | 3\n"
            "Step B | Role | 15 | 3 | 0 | 1 | 2",
            2,
        ),
    ],
)
def test_parse_valid(text, expected_count):
    steps, errors = parse_dsl(text)
    assert not errors
    assert len(steps) == expected_count


@pytest.mark.parametrize(
    "text,error_contains",
    [
        ("Step A | Role | 10 | 5 | 1 | 2", "expected 7 fields"),
        ("Step A | Role | ten | 5 | 1 | 2 | 3", "could not convert"),
        ("Step A | Role | 10 | 5 | 2 | 2 | 3", "manual must be 0 or 1"),
        ("Step A | Role | 10 | 5 | 1 | 2 | 200", "error_rate must"),
        ("Step A | Role | -1 | 5 | 1 | 2 | 3", "numeric values"),
        (" | Role | 10 | 5 | 1 | 2 | 3", "name is required"),
        ("Step A |  | 10 | 5 | 1 | 2 | 3", "role is required"),
        ("", ""),
        ("\n", ""),
    ],
)
def test_parse_errors(text, error_contains):
    steps, errors = parse_dsl(text)
    if error_contains:
        assert any(error_contains in error for error in errors)
    else:
        assert steps == []


def test_parse_multiple_errors():
    text = "Step A | Role | ten | 5 | 2 | 2 | 3"
    steps, errors = parse_dsl(text)
    assert steps == []
    assert errors


def test_parse_zero_frequency_allowed():
    steps, errors = parse_dsl("Step A | Role | 10 | 0 | 1 | 2 | 3")
    assert not errors
    assert len(steps) == 1
