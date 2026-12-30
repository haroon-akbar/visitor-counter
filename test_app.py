import fakeredis
import pytest

from app import create_app


@pytest.fixture
def server():
    return fakeredis.FakeServer()


@pytest.fixture
def client(server):
    return create_app(fakeredis.FakeRedis(server=server)).test_client()


def test_each_visit_adds_one(client):
    assert client.get("/api").json["visits"] == 1
    assert client.get("/api").json["visits"] == 2


def test_home_page_shows_the_count(client):
    response = client.get("/")
    assert response.status_code == 200
    assert '<p class="count">1</p>' in response.text


def test_ready_when_redis_is_up(client):
    assert client.get("/readyz").status_code == 200


def test_alive_but_not_ready_when_redis_is_down(client, server):
    server.connected = False
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 503
    assert client.get("/").status_code == 503


def test_home_page_explains_when_redis_is_down(client, server):
    server.connected = False
    response = client.get("/")
    assert response.status_code == 503
    assert "Cannot reach Redis" in response.text
    assert "<h1>" in response.text


def test_stylesheet_is_served(client):
    assert client.get("/static/style.css").status_code == 200
