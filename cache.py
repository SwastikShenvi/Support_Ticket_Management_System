from time import monotonic
TTL = 60
_cache = {}

def _key(user_id):
    return f'tickets:user:{user_id}'

def get(user_id):
    key = _key(user_id)
    entry = _cache.get(key)
    if entry is not None and monotonic() < entry[0]:
        return entry[1]
    _cache.pop(key, None)
    return None

def set(user_id, value, ttl_seconds=None):
    ttl = TTL if ttl_seconds is None else ttl_seconds
    if ttl <= 0:
        invalidate(user_id)
    else:
        _cache[_key(user_id)] = (monotonic() + ttl, value)

def invalidate(user_id):
    _cache.pop(_key(user_id), None)

def clear():
    _cache.clear()


