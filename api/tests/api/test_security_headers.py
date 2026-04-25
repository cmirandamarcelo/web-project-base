from httpx import AsyncClient


async def test_health_response_has_security_headers(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert "referrer-policy" in response.headers
    assert "permissions-policy" in response.headers


async def test_hsts_only_in_production(client: AsyncClient) -> None:
    # In test env (development), HSTS should NOT be set
    response = await client.get("/health")
    assert "strict-transport-security" not in response.headers
