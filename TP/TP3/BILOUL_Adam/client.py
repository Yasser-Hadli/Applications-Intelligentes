import httpx


def call_api(url, path, reading=None, key=""):
    with httpx.Client(base_url=url, timeout=5) as client:
        if reading is None:
            response = client.get(path)
        else:
            response = client.post(path, json=reading, headers={"X-API-Key": key})
        response.raise_for_status()
        return response.json()
