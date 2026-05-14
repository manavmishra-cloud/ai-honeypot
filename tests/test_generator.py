"""Smoke tests for the generator module. Skip cleanly if Ollama isn't running."""
import pytest

import generator


# Skip the whole module if Ollama isn't reachable
pytestmark = pytest.mark.skipif(
    not generator.is_ready(),
    reason="Ollama not running — skipping generator tests"
)


@pytest.fixture(autouse=True)
def _clear():
    generator.clear_cache()
    yield
    generator.clear_cache()


def test_employee_returns_dict_with_required_fields():
    e = generator.generate_employee()
    assert isinstance(e, dict)
    for field in ["name", "email", "title"]:
        assert field in e, f"missing field: {field}"
        assert isinstance(e[field], str) and e[field], f"empty field: {field}"


def test_credentials_returns_dict_with_role():
    c = generator.generate_credentials(role="admin")
    assert isinstance(c, dict)
    assert "username" in c
    assert c.get("role") == "admin"


def test_file_listing_returns_list():
    listing = generator.generate_file_listing("/finance/", count=3)
    assert isinstance(listing, list)
    assert len(listing) >= 1
    assert "name" in listing[0]


def test_file_content_returns_nonempty_string():
    s = generator.generate_file_content("README.md")
    assert isinstance(s, str)
    assert len(s) > 0


def test_chat_log_returns_list_of_turns():
    log = generator.generate_chat_log(["Alice", "Bob"], turns=3)
    assert isinstance(log, list)
    assert len(log) >= 1
    assert "text" in log[0] or "message" in log[0]  # tolerate LLM key variation


def test_dynamic_response_returns_dict():
    r = generator.generate_response(
        endpoint="login",
        attacker_input={"username": "test", "password": "test"},
    )
    assert isinstance(r, dict)
    assert len(r) > 0


def test_cache_consistency():
    """Same call twice should return the same object — that's the whole point."""
    a = generator.generate_employee(seed="finance")
    b = generator.generate_employee(seed="finance")
    assert a == b
    assert generator.cache_size() == 1  # one unique call cached


def test_cache_different_args_separate():
    generator.generate_employee(seed="finance")
    generator.generate_employee(seed="engineering")
    assert generator.cache_size() == 2
