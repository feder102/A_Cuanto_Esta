"""
Endpoints económicos (/api/v1/economic), contra una base SQLite en memoria sembrada en conftest.
"""
from datetime import date, timedelta


def test_get_economic_context_returns_latest_values_and_changes(api_client):
    response = api_client.get("/api/v1/economic/context")

    assert response.status_code == 200
    data = response.json()
    assert float(data["inflation_monthly"]) == 2.5          # el más reciente de los dos meses
    assert float(data["inflation_yearly"]) == 30.0
    assert float(data["dollar_blue"]) == 1100.0
    assert float(data["dollar_blue_change"]) == 10.0        # 1000 -> 1100
    assert float(data["risk_country"]) == 900.0
    assert float(data["inflation_monthly_change"]) == 0.5   # +0,5 pp frente al mes anterior
    assert data["plazo_fijo_rate"] is None                  # sin dato: null, no error
    assert "last_updated" in data


def test_get_economic_context_without_data_returns_nulls():
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool

    from app.config.database import Base, get_db
    from app.main import app

    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)

    def empty_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = empty_db
    try:
        data = TestClient(app).get("/api/v1/economic/context").json()
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()
    assert data["dollar_blue"] is None and data["inflation_monthly"] is None


def test_get_inflation_history_monthly_is_ordered_newest_first(api_client):
    response = api_client.get("/api/v1/economic/inflation/history?type=monthly")

    assert response.status_code == 200
    rows = response.json()
    assert [float(r["value"]) for r in rows] == [2.5, 2.0]
    assert rows[0]["date"] > rows[1]["date"]


def test_get_inflation_history_yearly_only_returns_yearly(api_client):
    rows = api_client.get("/api/v1/economic/inflation/history?type=yearly").json()

    assert [float(r["value"]) for r in rows] == [30.0]


def test_inflation_history_months_window_cuts_older_records(api_client):
    rows = api_client.get("/api/v1/economic/inflation/history?type=monthly&months=1").json()

    assert [float(r["value"]) for r in rows] == [2.5]       # el de hace 60 días queda afuera
    assert all(r["date"] >= str(date.today() - timedelta(days=32)) for r in rows)


def test_inflation_history_rejects_invalid_type(api_client):
    assert api_client.get("/api/v1/economic/inflation/history?type=weekly").status_code == 422


def test_health_check_endpoint(api_client):
    response = api_client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}
