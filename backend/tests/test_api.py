import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.database import get_session
from app.main import app


@pytest.fixture
def client():
    # Every test gets its own empty in-memory database.
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        # An in-memory database exists per connection; StaticPool keeps one
        # connection, so every request of a test sees the same data.
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)

    def override_session():
        with Session(engine) as session:
            yield session

    # Routes now get the test database instead of crm.db.
    app.dependency_overrides[get_session] = override_session
    yield TestClient(app)
    app.dependency_overrides.clear()


def make_customer(client, name="Bäckerei Huber"):
    return client.post("/api/customers", json={"name": name}).json()


def make_opportunity(client, customer_id, value_cents=100_000, stage="qualification"):
    response = client.post(
        "/api/opportunities",
        json={
            "customer_id": customer_id,
            "title": "Kassensystem",
            "value_cents": value_cents,
            "stage": stage,
            "expected_close_date": "2027-01-31",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_customer_search_is_case_insensitive(client):
    make_customer(client, "Bäckerei Huber")
    make_customer(client, "Metallbau Maier")
    result = client.get("/api/customers", params={"q": "METALL"}).json()
    assert [customer["name"] for customer in result] == ["Metallbau Maier"]


def test_customer_search_matches_industry_and_city(client):
    client.post("/api/customers", json={"name": "A", "industry": "Handwerk", "city": "Augsburg"})
    client.post("/api/customers", json={"name": "B", "industry": "Handel", "city": "München"})
    by_industry = client.get("/api/customers", params={"q": "handw"}).json()
    by_city = client.get("/api/customers", params={"q": "münchen"}).json()
    assert [c["name"] for c in by_industry] == ["A"]
    assert [c["name"] for c in by_city] == ["B"]


def test_customer_list_counts_only_open_opportunities(client):
    customer_id = make_customer(client)["id"]
    make_customer(client, "Ohne Deals")
    make_opportunity(client, customer_id, 100_000, "proposal")
    make_opportunity(client, customer_id, 50_000, "negotiation")
    make_opportunity(client, customer_id, 70_000, "won")
    rows = {c["name"]: c for c in client.get("/api/customers").json()}
    assert rows["Bäckerei Huber"]["open_count"] == 2
    assert rows["Bäckerei Huber"]["open_total_cents"] == 150_000
    assert rows["Ohne Deals"]["open_count"] == 0
    assert rows["Ohne Deals"]["open_total_cents"] == 0


def test_blank_customer_name_is_rejected(client):
    assert client.post("/api/customers", json={"name": "   "}).status_code == 422


def test_contact_belongs_to_customer(client):
    customer = make_customer(client)
    url = f"/api/customers/{customer['id']}/contacts"
    client.post(url, json={"first_name": "Anna", "last_name": "Huber"})
    assert [contact["first_name"] for contact in client.get(url).json()] == ["Anna"]


def test_contact_for_unknown_customer_returns_404(client):
    response = client.post(
        "/api/customers/999/contacts", json={"first_name": "A", "last_name": "B"}
    )
    assert response.status_code == 404


def test_deleting_customer_removes_contacts_and_opportunities(client):
    customer = make_customer(client)
    client.post(
        f"/api/customers/{customer['id']}/contacts",
        json={"first_name": "Anna", "last_name": "Huber"},
    )
    make_opportunity(client, customer["id"])
    assert client.delete(f"/api/customers/{customer['id']}").status_code == 204
    assert client.get("/api/opportunities").json() == []


def test_activities_are_listed_newest_first(client):
    customer = make_customer(client)
    url = f"/api/customers/{customer['id']}/activities"
    client.post(url, json={"kind": "call", "occurred_on": "2026-11-02", "text": "Erstkontakt"})
    client.post(url, json={"kind": "meeting", "occurred_on": "2026-11-20", "text": "Vor Ort"})
    assert [a["text"] for a in client.get(url).json()] == ["Vor Ort", "Erstkontakt"]


def test_blank_activity_text_is_rejected(client):
    customer = make_customer(client)
    response = client.post(
        f"/api/customers/{customer['id']}/activities",
        json={"occurred_on": "2026-11-02", "text": "  "},
    )
    assert response.status_code == 422


def test_deleting_customer_removes_activities(client):
    customer = make_customer(client)
    activity = client.post(
        f"/api/customers/{customer['id']}/activities",
        json={"occurred_on": "2026-11-02", "text": "Notiz"},
    ).json()
    client.delete(f"/api/customers/{customer['id']}")
    assert client.delete(f"/api/activities/{activity['id']}").status_code == 404


def test_negative_value_is_rejected(client):
    customer = make_customer(client)
    response = client.post(
        "/api/opportunities",
        json={
            "customer_id": customer["id"],
            "title": "Test",
            "value_cents": -1,
            "expected_close_date": "2027-01-31",
        },
    )
    assert response.status_code == 422


def test_opportunity_for_unknown_customer_returns_404(client):
    response = client.post(
        "/api/opportunities",
        json={
            "customer_id": 999,
            "title": "Test",
            "value_cents": 1,
            "expected_close_date": "2027-01-31",
        },
    )
    assert response.status_code == 404


def test_change_stage_is_persisted(client):
    opportunity = make_opportunity(client, make_customer(client)["id"])
    url = f"/api/opportunities/{opportunity['id']}/stage"
    assert client.patch(url, json={"stage": "proposal"}).json()["stage"] == "proposal"
    assert client.get("/api/opportunities").json()[0]["stage"] == "proposal"


def test_unknown_stage_is_rejected(client):
    opportunity = make_opportunity(client, make_customer(client)["id"])
    url = f"/api/opportunities/{opportunity['id']}/stage"
    assert client.patch(url, json={"stage": "maybe"}).status_code == 422


def test_opportunity_filter_by_stage_and_customer_name(client):
    huber = make_customer(client, "Bäckerei Huber")["id"]
    maier = make_customer(client, "Metallbau Maier")["id"]
    make_opportunity(client, huber, stage="won")
    make_opportunity(client, maier)
    by_stage = client.get("/api/opportunities", params={"stage": "won"}).json()
    by_name = client.get("/api/opportunities", params={"q": "maier"}).json()
    assert [item["customer_id"] for item in by_stage] == [huber]
    assert [item["customer_id"] for item in by_name] == [maier]


def test_pipeline_lists_all_stages_when_empty(client):
    pipeline = client.get("/api/pipeline").json()
    assert len(pipeline["stages"]) == 6
    assert pipeline["open_total_cents"] == 0
    assert pipeline["forecast_cents"] == 0


def test_pipeline_totals_and_forecast(client):
    customer_id = make_customer(client)["id"]
    make_opportunity(client, customer_id, 100_000, "qualification")  # 10 % -> 10,000
    make_opportunity(client, customer_id, 200_000, "proposal")  # 60 % -> 120,000
    make_opportunity(client, customer_id, 50_000, "won")  # 100 % -> 50,000
    make_opportunity(client, customer_id, 70_000, "lost")  # 0 % -> 0

    pipeline = client.get("/api/pipeline").json()
    proposal = next(s for s in pipeline["stages"] if s["stage"] == "proposal")
    assert proposal == {
        "stage": "proposal",
        "probability": 60,
        "count": 1,
        "total_cents": 200_000,
        "weighted_cents": 120_000,
    }
    assert pipeline["open_total_cents"] == 300_000
    assert pipeline["forecast_cents"] == 180_000


def test_pipeline_filtered_by_customer(client):
    huber_id = make_customer(client)["id"]
    meier_id = make_customer(client, "Metzgerei Meier")["id"]
    make_opportunity(client, huber_id, 100_000, "proposal")  # 60 % -> 60,000
    make_opportunity(client, meier_id, 500_000, "negotiation")

    pipeline = client.get(f"/api/pipeline?customer_id={huber_id}").json()
    assert pipeline["open_total_cents"] == 100_000
    assert pipeline["forecast_cents"] == 60_000
    # Without the filter both customers count.
    assert client.get("/api/pipeline").json()["open_total_cents"] == 600_000


def test_cent_amounts_add_up_exactly(client):
    # 0.1 + 0.2 != 0.3 with floats; whole cents must stay exact.
    customer_id = make_customer(client)["id"]
    make_opportunity(client, customer_id, 10)
    make_opportunity(client, customer_id, 20)
    assert client.get("/api/pipeline").json()["open_total_cents"] == 30
