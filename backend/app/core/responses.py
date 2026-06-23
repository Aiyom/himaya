from typing import Any


def api_response(data: Any = None, error: Any = None, meta: Any = None) -> dict:
    return {
        "data": data,
        "error": error,
        "meta": meta,
    }
