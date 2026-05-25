from httpx import AsyncClient


async def test_word_frequency_returns_meta(
    client: AsyncClient,
    auth_headers: dict[str, str],
    en_config: dict[str, object],
) -> None:
    response = await client.post(
        "/api/v1/analyses/word-frequency",
        headers=auth_headers,
        json={
            "text": "Academic writing writing requires careful revision and careful evidence.",
            "config": en_config,
            "topN": 20,
        },
    )
    body = response.json()
    assert body["code"] == 0
    assert body["data"]["summary"]["totalTokens"] > 0
    assert body["data"]["items"][0]["token"] in {"writing", "careful"}
    assert body["data"]["meta"]["profile"]["id"] == "profile-en-academic"
    assert body["data"]["meta"]["resources"]


async def test_ngram_selects_three_grams(
    client: AsyncClient,
    auth_headers: dict[str, str],
    en_config: dict[str, object],
) -> None:
    response = await client.post(
        "/api/v1/analyses/ngram",
        headers=auth_headers,
        json={
            "text": "genre analysis supports genre analysis in academic writing",
            "config": en_config,
            "n": 3,
            "topN": 10,
        },
    )
    body = response.json()
    assert body["code"] == 0
    assert body["data"]["n"] == 3
    assert body["data"]["items"]


async def test_lexical_diversity_explains_unavailable_sttr(
    client: AsyncClient,
    auth_headers: dict[str, str],
    en_config: dict[str, object],
) -> None:
    text = " ".join(["academic"] * 20 + [f"term{i}" for i in range(40)])
    response = await client.post(
        "/api/v1/analyses/lexical-diversity",
        headers=auth_headers,
        json={"text": text, "config": en_config},
    )
    body = response.json()
    assert body["code"] == 0
    assert body["data"]["metrics"]["ttr"] is not None
    assert body["data"]["metrics"]["sttr"] is None
    assert body["data"]["meta"]["warnings"][0]["code"] == "STTR_UNAVAILABLE"


async def test_log_likelihood_direct_does_not_consume_quota(
    client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    for _ in range(5):
        response = await client.post(
            "/api/v1/analyses/log-likelihood",
            headers=auth_headers,
            json={
                "mode": "direct",
                "input": {
                    "freqCorpus1": 10,
                    "sizeCorpus1": 1000,
                    "freqCorpus2": 2,
                    "sizeCorpus2": 1000,
                },
            },
        )
        assert response.json()["code"] == 0


async def test_log_likelihood_text_returns_ranked_items(
    client: AsyncClient,
    auth_headers: dict[str, str],
    en_config: dict[str, object],
) -> None:
    response = await client.post(
        "/api/v1/analyses/log-likelihood",
        headers=auth_headers,
        json={
            "mode": "text",
            "input": {
                "textCorpus1": "method method method result analysis academic",
                "textCorpus2": "student student classroom feedback writing",
                "config": en_config,
            },
            "topN": 10,
        },
    )
    body = response.json()
    assert body["code"] == 0
    assert body["data"]["items"]
    assert body["data"]["meta"]["method"]["summary"].startswith("使用 Dunning")


async def test_clean_preview_does_not_consume_quota_but_confirm_does(
    client: AsyncClient,
    auth_headers: dict[str, str],
    zh_config: dict[str, object],
) -> None:
    text = "标题\n\n\n1\n正文内容[1]\n\n\n结束"
    for _ in range(4):
        preview = await client.post(
            "/api/v1/analyses/clean-preview",
            headers=auth_headers,
            json={"text": text, "config": zh_config},
        )
        assert preview.json()["code"] == 0

    for _ in range(3):
        confirmed = await client.post(
            "/api/v1/analyses/clean",
            headers=auth_headers,
            json={"text": text, "config": zh_config},
        )
        assert confirmed.json()["code"] == 0

    over = await client.post(
        "/api/v1/analyses/clean",
        headers=auth_headers,
        json={"text": text, "config": zh_config},
    )
    assert over.json()["code"] == 1001


async def test_cleaning_rule_set_can_be_selected(
    client: AsyncClient,
    auth_headers: dict[str, str],
    zh_config: dict[str, object],
) -> None:
    text = "<p>正文</p>\nhttps://example.com\n广告\n\n\n结束"
    config = {
        **zh_config,
        "resources": {"cleaningRules": {"id": "clean-web-text"}},
    }
    response = await client.post(
        "/api/v1/analyses/clean-preview",
        headers=auth_headers,
        json={"text": text, "config": config},
    )
    body = response.json()
    assert body["code"] == 0
    assert "<p>" not in body["data"]["cleanedText"]
    assert "https://example.com" not in body["data"]["cleanedText"]
    assert "rm-html-tags" in body["data"]["stats"]["rulesApplied"]
    assert body["data"]["meta"]["resources"][0]["id"] == "clean-web-text"


async def test_cleaning_rules_override_selected_rule_set(
    client: AsyncClient,
    auth_headers: dict[str, str],
    zh_config: dict[str, object],
) -> None:
    text = "<p>正文</p>\nhttps://example.com\n\n\n结束"
    config = {
        **zh_config,
        "resources": {"cleaningRules": {"id": "clean-web-text"}},
    }
    response = await client.post(
        "/api/v1/analyses/clean-preview",
        headers=auth_headers,
        json={"text": text, "config": config, "rules": ["rm-extra-blank"]},
    )
    body = response.json()
    assert body["code"] == 0
    assert "<p>正文</p>" in body["data"]["cleanedText"]
    assert "https://example.com" in body["data"]["cleanedText"]
    assert body["data"]["stats"]["rulesApplied"] == ["rm-extra-blank"]


async def test_analysis_quota_is_visible_from_me(
    client: AsyncClient,
    auth_headers: dict[str, str],
    en_config: dict[str, object],
) -> None:
    response = await client.post(
        "/api/v1/analyses/word-frequency",
        headers=auth_headers,
        json={
            "text": "academic writing requires careful revision",
            "config": en_config,
            "topN": 20,
        },
    )
    assert response.json()["code"] == 0

    me = await client.get("/api/v1/auth/me", headers=auth_headers)
    assert me.json()["data"]["quota"]["analysisUsed"] == 1
