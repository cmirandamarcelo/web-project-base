from collections.abc import Generator

import pytest
from httpx import AsyncClient

from app.core.rate_limit import limiter


@pytest.fixture(autouse=True)
def reset_limiter() -> Generator[None, None, None]:
    """Each test starts with a clean rate limit state."""
    limiter.reset()
    yield
    limiter.reset()


async def test_login_rate_limit_blocks_after_5_attempts(client: AsyncClient) -> None:
    payload = {"email": "test@test.com", "senha": "anything"}
    # 5 attempts allowed (all should fail auth, not rate-limit)
    for _ in range(5):
        response = await client.post("/auth/login", json=payload)
        assert response.status_code in (401, 422)  # not yet rate-limited
    # 6th attempt should be blocked by rate limit
    response = await client.post("/auth/login", json=payload)
    assert response.status_code == 429
