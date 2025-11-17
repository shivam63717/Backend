from app.core.errors import envelope


def test_envelope_structure():
    payload = envelope(data={"hello": "world"}, meta={"page": 1})
    assert payload["data"]["hello"] == "world"
    assert payload["meta"]["page"] == 1
    assert payload["errors"] == []

