from httpx import AsyncClient


async def test_health(client: AsyncClient) -> None:
    response = await client.get("/health")
    body = response.json()
    assert response.status_code == 200
    assert body["code"] == 0
    assert body["data"]["status"] == "ok"


async def test_login_and_me(client: AsyncClient) -> None:
    login = await client.post("/api/v1/auth/login", json={"code": "abc"})
    token = login.json()["data"]["token"]

    me = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    body = me.json()
    assert body["code"] == 0
    assert body["data"]["openid"] == "test_abc"
    assert body["data"]["quota"]["analysisLimit"] == 3


async def test_login_reuses_persisted_user(client: AsyncClient) -> None:
    first = await client.post("/api/v1/auth/login", json={"code": "same-user"})
    second = await client.post("/api/v1/auth/login", json={"code": "same-user"})

    assert first.json()["data"]["isNewUser"] is True
    assert second.json()["data"]["isNewUser"] is False


async def test_protected_endpoint_requires_token(
    client: AsyncClient, en_config: dict[str, object]
) -> None:
    response = await client.post(
        "/api/v1/analyses/word-frequency",
        json={
            "text": "academic writing requires careful revision",
            "config": en_config,
            "topN": 20,
        },
    )
    body = response.json()
    assert body["code"] == 2001


async def test_resources_and_profiles(client: AsyncClient) -> None:
    profiles = await client.get("/api/v1/analysis-profiles", params={"language": "en"})
    resources = await client.get("/api/v1/resources", params={"category": "tokenizer"})
    detail = await client.get("/api/v1/resources/tok-nltk-punkt")

    assert profiles.json()["data"]["total"] >= 1
    assert resources.json()["data"]["items"][0]["category"] == "tokenizer"
    assert detail.json()["data"]["id"] == "tok-nltk-punkt"
