from app import app, generate_ticket_number


def test_ticket_number_format():
    assert generate_ticket_number("a", 0) == "A-001"
    assert generate_ticket_number("b", 9) == "B-010"


def test_index_page():
    client = app.test_client()
    resp = client.get("/")
    assert resp.status_code == 200
