import json
from typing import Any, Dict, Optional

import redis

from .config import redis_queue_config


class RedisQueue:
    def __init__(self):
        self._client = redis.Redis(
            host=redis_queue_config.host,
            port=redis_queue_config.port,
            db=redis_queue_config.db,
            password=redis_queue_config.password,
            decode_responses=True,
        )
        self._list = redis_queue_config.raw_list

    def push(self, payload: Dict[str, Any]) -> None:
        data = json.dumps(payload)
        self._client.rpush(self._list, data)

    def pop(self, block: bool = True, timeout: int = 5) -> Optional[Dict[str, Any]]:
        if block:
            result = self._client.blpop(self._list, timeout=timeout)
            if not result:
                return None
            _, data = result
        else:
            data = self._client.lpop(self._list)
            if data is None:
                return None
        try:
            return json.loads(data)
        except Exception:
            return None


def get_queue() -> RedisQueue:
    return RedisQueue()
