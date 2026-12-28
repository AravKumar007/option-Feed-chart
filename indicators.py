def ema(values, n):
    out, k = [], 2 / (n + 1)
    for v in values:
        out.append(v if not out else v * k + out[-1] * (1 - k))
    return out


def rsi(closes, n=14):
    """Wilder RSI. None until enough candles."""
    out, gain, loss = [None] * len(closes), 0.0, 0.0
    for i in range(1, len(closes)):
        d = closes[i] - closes[i - 1]
        w = min(i, n)
        gain += (max(d, 0) - gain) / w
        loss += (max(-d, 0) - loss) / w
        if i >= n:
            out[i] = 100 - 100 / (1 + gain / loss) if loss else (100.0 if gain else 50.0)
    return out


def value_area(profile, share=0.7):
    """profile = {price: volume}. Returns (poc, vah, val)."""
    if not profile:
        return None
    prices = sorted(profile)
    lo = hi = prices.index(max(profile, key=profile.get))
    poc, got, total = prices[lo], profile[prices[lo]], sum(profile.values())
    while got < total * share:
        below = profile[prices[lo - 1]] if lo > 0 else -1
        above = profile[prices[hi + 1]] if hi < len(prices) - 1 else -1
        if above >= below:
            hi, got = hi + 1, got + above
        else:
            lo, got = lo - 1, got + below
    return poc, prices[hi], prices[lo]
