"""GitHub REST API 클라이언트."""

from __future__ import annotations

import requests


class GitHub:
    def __init__(self, token: str, repo: str):
        self.repo = repo
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        })

    def _url(self, path: str) -> str:
        return f"https://api.github.com/repos/{self.repo}/{path.lstrip('/')}"

    def get(self, path: str, **kwargs) -> requests.Response:
        response = self.session.get(self._url(path), timeout=30, **kwargs)
        response.raise_for_status()
        return response

    def get_optional(self, path: str, **kwargs) -> requests.Response | None:
        """없는 경로(404)면 None을 돌려준다."""
        response = self.session.get(self._url(path), timeout=30, **kwargs)
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return response

    def get_all(self, path: str, key: str | None = None) -> list:
        items, url = [], self._url(path)
        params = {"per_page": 100}
        while url:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            items.extend(data[key] if key else data)
            url, params = response.links.get("next", {}).get("url"), None
        return items

    def send(self, method: str, path: str, body: dict) -> dict:
        response = self.session.request(method, self._url(path), json=body, timeout=30)
        if not response.ok:
            raise RuntimeError(f"{method} {path} 실패 ({response.status_code}): {response.text[:500]}")
        return response.json()
