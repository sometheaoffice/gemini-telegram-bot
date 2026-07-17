from bot.security.rate_limiter import RateLimiter


async def test_allows_requests_under_the_limit():
    limiter = RateLimiter(max_requests=3, window_seconds=60)

    assert await limiter.allow(user_id=1) is True
    assert await limiter.allow(user_id=1) is True
    assert await limiter.allow(user_id=1) is True


async def test_blocks_requests_over_the_limit():
    limiter = RateLimiter(max_requests=2, window_seconds=60)

    assert await limiter.allow(user_id=1) is True
    assert await limiter.allow(user_id=1) is True
    assert await limiter.allow(user_id=1) is False  # 3rd request, over limit


async def test_different_users_have_independent_limits():
    limiter = RateLimiter(max_requests=1, window_seconds=60)

    assert await limiter.allow(user_id=1) is True
    # user 2 should NOT be blocked by user 1's usage
    assert await limiter.allow(user_id=2) is True