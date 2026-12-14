"""SSRF-safe HTTP fetching for agent web tools."""

from __future__ import annotations

import ipaddress
import socket
from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit, urlunsplit

import httpx

ALLOWED_SCHEMES = {"http", "https"}
ALLOWED_PORTS = {80, 443}
IPAddress = ipaddress.IPv4Address | ipaddress.IPv6Address
Resolver = Callable[[str, int], list[str]]


class URLSecurityError(ValueError):
    """Raised when a URL violates the web access policy."""


@dataclass(frozen=True)
class FetchResult:
    url: str
    status_code: int
    content_type: str
    content: bytes
    truncated: bool


def _default_resolver(host: str, port: int) -> list[str]:
    infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    addresses: list[str] = []
    for info in infos:
        sockaddr = info[4]
        if sockaddr and sockaddr[0] not in addresses:
            addresses.append(str(sockaddr[0]))
    return addresses


def _is_public_address(value: str) -> bool:
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        return False
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
        address = address.ipv4_mapped
    return not (
        address.is_private
        or address.is_loopback
        or address.is_link_local
        or address.is_reserved
        or address.is_multicast
        or address.is_unspecified
        or address in ipaddress.ip_network("100.64.0.0/10")
    )


def validate_url(url: str, *, resolver: Resolver | None = None) -> tuple[str, int, list[str]]:
    """Validate scheme, credentials, port and resolved IP addresses."""

    if not isinstance(url, str) or not url.strip():
        raise URLSecurityError("URL vacía")
    candidate = url.strip()
    parts = urlsplit(candidate)
    scheme = parts.scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        raise URLSecurityError(f"Esquema no permitido: {scheme or '(vacío)'}")
    if parts.username or parts.password:
        raise URLSecurityError("No se permiten credenciales embebidas en la URL")
    host = parts.hostname
    if not host:
        raise URLSecurityError("La URL no tiene host")
    port = parts.port or (443 if scheme == "https" else 80)
    if port not in ALLOWED_PORTS:
        raise URLSecurityError(f"Puerto no permitido: {port}")
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        literal = None
    if literal is not None:
        addresses = [str(literal)]
    else:
        resolve = resolver or _default_resolver
        try:
            addresses = resolve(host, port)
        except OSError as exc:
            raise URLSecurityError(f"No se pudo resolver el host: {host}") from exc
    if not addresses:
        raise URLSecurityError(f"El host no resolvió a ninguna dirección: {host}")
    for address in addresses:
        if not _is_public_address(address):
            raise URLSecurityError("La URL apunta a una dirección IP no pública")
    return candidate, port, addresses


def _truncate_url_for_log(url: str) -> str:
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def safe_get(
    client: httpx.Client,
    url: str,
    *,
    max_bytes: int = 2 * 1024 * 1024,
    max_redirects: int = 5,
    timeout: float = 15.0,
    resolver: Resolver | None = None,
    headers: dict[str, str] | None = None,
) -> FetchResult:
    """GET a URL with SSRF validation on every hop and a streaming size cap."""

    current = url
    request_headers = {"User-Agent": "atlas-research-agent/0.1"}
    if headers:
        request_headers.update(headers)
    for _ in range(max_redirects + 1):
        current, _, _ = validate_url(current, resolver=resolver)
        with client.stream(
            "GET", current, headers=request_headers, timeout=timeout, follow_redirects=False
        ) as response:
            if response.is_redirect:
                location = response.headers.get("location")
                if not location:
                    raise URLSecurityError("Redirección sin cabecera Location")
                current = urljoin(current, location)
                continue
            content_type = (
                response.headers.get("content-type", "application/octet-stream").split(";")[0].strip().lower()
            )
            chunks: list[bytes] = []
            total = 0
            truncated = False
            for chunk in response.iter_bytes():
                remaining = max_bytes - total
                if remaining <= 0:
                    truncated = True
                    break
                if len(chunk) > remaining:
                    chunks.append(chunk[:remaining])
                    total += remaining
                    truncated = True
                    break
                chunks.append(chunk)
                total += len(chunk)
            return FetchResult(
                url=current,
                status_code=response.status_code,
                content_type=content_type,
                content=b"".join(chunks),
                truncated=truncated,
            )
    raise URLSecurityError(f"Demasiadas redirecciones al acceder a {_truncate_url_for_log(url)}")
