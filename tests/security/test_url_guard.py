from __future__ import annotations

import httpx
import pytest

from atlas.security.url_guard import URLSecurityError, safe_get, validate_url


def _public_resolver(host: str, port: int) -> list[str]:
    return {
        "example.org": ["93.184.216.34"],
        "private.example": ["10.0.0.5"],
        "redirect.example": ["93.184.216.34"],
    }.get(host, ["127.0.0.1"])


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/passwd",
        "ftp://example.org/file",
        "gopher://example.org/",
        "javascript:alert(1)",
        "http://user:pass@example.org/",
        "http://127.0.0.1/",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.1/",
        "http://192.168.1.1/",
        "http://[::1]/",
        "http://[::ffff:127.0.0.1]/",
        "http://0.0.0.0/",
        "http://example.org:8080/",
        "http://private.example/",
        "/relative/url",
        "",
    ],
)
def test_blocked_urls(url: str) -> None:
    with pytest.raises(URLSecurityError):
        validate_url(url, resolver=_public_resolver)


def test_public_url_is_allowed() -> None:
    url, port, addresses = validate_url("https://example.org/path", resolver=_public_resolver)
    assert url == "https://example.org/path"
    assert port == 443
    assert addresses == ["93.184.216.34"]


def test_redirect_to_private_address_is_blocked() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "example.org":
            return httpx.Response(302, headers={"location": "http://private.example/secret"})
        return httpx.Response(200, text="should not be reached")

    with httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=False) as client:
        with pytest.raises(URLSecurityError):
            safe_get(client, "https://example.org/", resolver=_public_resolver)


def test_redirect_to_file_scheme_is_blocked() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(301, headers={"location": "file:///etc/passwd"})

    with httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=False) as client:
        with pytest.raises(URLSecurityError):
            safe_get(client, "https://example.org/", resolver=_public_resolver)


def test_safe_get_follows_valid_redirect_and_truncates() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/start":
            return httpx.Response(302, headers={"location": "https://example.org/final"})
        return httpx.Response(200, text="x" * 100, headers={"content-type": "text/plain"})

    with httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=False) as client:
        result = safe_get(client, "https://example.org/start", max_bytes=20, resolver=_public_resolver)
    assert result.url == "https://example.org/final"
    assert result.status_code == 200
    assert len(result.content) == 20
    assert result.truncated is True


def test_too_many_redirects() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"location": "https://example.org/loop"})

    with httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=False) as client:
        with pytest.raises(URLSecurityError, match="redirecciones"):
            safe_get(client, "https://example.org/loop", max_redirects=2, resolver=_public_resolver)
