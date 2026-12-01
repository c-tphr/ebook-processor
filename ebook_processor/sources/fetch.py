"""One web request, with limits.

Used for the pictures of a document and for the page at an address. Standard library only.
"""

from __future__ import annotations

import http.client
import ipaddress
import os
import socket
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from dataclasses import dataclass
from typing import Any

# A site answers a browser. This is one request for one page the reader asked for.
AGENT = "Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0"
PAGE_LIMIT, PAGE_SECONDS = 10 * 1024 * 1024, 20
PICTURE_LIMIT, PICTURE_SECONDS = 5 * 1024 * 1024, 10


class FetchError(Exception):
    """``status`` is the server's answer when there was one; ``reason`` names the other cases."""

    def __init__(self, message: str, status: int | None = None, reason: str = "", detail: str = "") -> None:
        super().__init__(message)
        self.status, self.reason, self.detail = status, reason, detail  # detail: the system's own words, for the log


@dataclass
class Fetched:
    data: bytes
    kind: str  # the content type, without its parameters
    charset: str | None
    url: str  # where the answer came from, after redirects


def tls_context() -> ssl.SSLContext:
    """The system's certificates; ``certifi``'s when the system has none for Python (the python.org Python on a
    Mac, before its "Install Certificates" step), so that a web address can be fetched at all. Certificates in a
    folder (``capath``) are read only when needed, so they are not counted: such a folder with files is enough."""
    context = ssl.create_default_context()
    if not context.get_ca_certs() and not context.cert_store_stats().get("x509_ca") and not _certificate_folder():
        import certifi
        context.load_verify_locations(certifi.where())
    return context


def _certificate_folder() -> bool:
    """Whether the system's folder of certificates holds any."""
    folder = ssl.get_default_verify_paths().capath
    if not folder:
        return False
    try:
        with os.scandir(folder) as found:
            return any(e.is_file() for e in found)
    except OSError:
        return False


def private_address(ip: str) -> bool:
    """Whether an address is this computer or the local network (a home or office network, a carrier's or a VPN's
    shared range)."""
    try:
        address = ipaddress.ip_address(ip.split("%")[0])
    except ValueError:
        return False
    address = getattr(address, "ipv4_mapped", None) or address
    return not address.is_global


def is_private(host: str) -> bool:
    """Whether a host name leads to this computer or the local network."""
    try:
        found = socket.getaddrinfo(host, None)
    except OSError:
        return False
    return any(private_address(entry[4][0]) for entry in found)


def _checked(sock: socket.socket) -> None:
    """The address a connection really reached: a name may lead elsewhere the second time it is looked up."""
    if private_address(sock.getpeername()[0]):
        sock.close()
        raise FetchError("an address on this computer or the local network is not fetched", reason="private")


class _HTTP(http.client.HTTPConnection):
    """A connection whose other end is checked as soon as it is made, before anything is sent on it."""

    def connect(self) -> None:
        super().connect()
        _checked(self.sock)


class _HTTPS(http.client.HTTPConnection):
    """An https connection that checks its other end before the TLS handshake, with the TLS context it is given.
    It is an HTTPConnection that wraps its own socket: ``http.client.HTTPSConnection`` keeps the context and the
    making of the socket under private names."""

    default_port = http.client.HTTPS_PORT

    def __init__(self, host: str, port: int | None = None, *, context: ssl.SSLContext, **kwargs: Any) -> None:
        super().__init__(host, port, **kwargs)
        self.context = context

    def connect(self) -> None:
        super().connect()
        _checked(self.sock)
        self.sock = self.context.wrap_socket(self.sock, server_hostname=self.host)


class _Proxies(urllib.request.ProxyHandler):
    """urllib's proxies, from the system's settings. A request is noted (``proxied``) at the moment this handler
    hands it to a proxy, for each request and each redirect: its connection then reaches the proxy, which looks the
    name up and guards the network, so the other end of that connection is not checked."""

    def proxy_open(self, req, proxy, type):  # type: ignore[no-untyped-def]
        set_proxy = req.set_proxy

        def noted(host: str, kind: str) -> None:
            req.proxied = True
            set_proxy(host, kind)
        req.set_proxy = noted
        return super().proxy_open(req, proxy, type)


def _through_proxy(req: urllib.request.Request) -> bool:
    """Whether ``_Proxies`` handed this request to a proxy."""
    return bool(getattr(req, "proxied", False))


class _Public(urllib.request.HTTPHandler):
    def http_open(self, req):  # type: ignore[no-untyped-def]
        return self.do_open(http.client.HTTPConnection if _through_proxy(req) else _HTTP, req)


class _PublicS(urllib.request.HTTPSHandler):
    def __init__(self) -> None:
        self.tls = tls_context()
        super().__init__(context=self.tls)

    def https_open(self, req):  # type: ignore[no-untyped-def]
        return self.do_open(http.client.HTTPSConnection if _through_proxy(req) else _HTTPS, req, context=self.tls)


class _Guard(urllib.request.HTTPRedirectHandler):
    """A redirect must stay on the web when the first address was on it, or had to be."""

    def __init__(self, public_only: bool) -> None:
        self.public_only = public_only

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        check(newurl, self.public_only)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def check(url: str, public_only: bool) -> None:
    parts = urllib.parse.urlsplit(url)
    if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
        raise FetchError("only addresses that begin with http:// or https:// can be fetched", reason="scheme")
    if public_only and is_private(parts.hostname):
        raise FetchError("an address on this computer or the local network is not fetched", reason="private")


def get(url: str, limit: int = PAGE_LIMIT, seconds: float = PAGE_SECONDS, public_only: bool = False,
        accept: str = "text/html,application/xhtml+xml;q=0.9,*/*;q=0.5") -> Fetched:
    check(url, public_only)
    # after a first address on the web, the answer must stay there: no redirect, and no second look-up of a name,
    # may lead to this computer or the local network. A request through a proxy reaches the proxy, which looks the
    # name up: where that page comes from is the proxy's to guard. This is decided for each request and redirect,
    # as a proxy may be set for http or https only.
    public = public_only or not is_private(urllib.parse.urlsplit(url).hostname or "")
    request = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": accept,
                                                   "Accept-Language": "en,*;q=0.5", "Accept-Encoding": "gzip, deflate"})
    opener = urllib.request.build_opener(_Guard(public), *([_Proxies(), _Public(), _PublicS()] if public else
                                                            [urllib.request.HTTPSHandler(context=tls_context())]))
    until = time.monotonic() + seconds  # one limit of time for the whole answer, not for each read of it
    try:
        with opener.open(request, timeout=seconds) as reply:
            parts, size = [], 0
            while size <= limit:
                if time.monotonic() > until:
                    raise TimeoutError()
                chunk = reply.read(min(65536, limit + 1 - size))
                if not chunk:
                    break
                parts.append(chunk)
                size += len(chunk)
            data = b"".join(parts)
            if len(data) > limit:
                raise FetchError(f"the answer is larger than {limit // (1024 * 1024)} MB", reason="size")
            encoding = (reply.headers.get("Content-Encoding") or "").lower()
            try:  # unpacked up to the limit and no further: half a megabyte can unpack to half a gigabyte
                if encoding == "gzip":
                    data = zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(data, limit + 1)
                elif encoding == "deflate":
                    data = zlib.decompressobj(zlib.MAX_WBITS if data[:1] == b"\x78" else -zlib.MAX_WBITS).decompress(data, limit + 1)
            except (OSError, EOFError, zlib.error) as exc:
                raise FetchError("the answer could not be unpacked", reason="broken") from exc
            if len(data) > limit:
                raise FetchError(f"the answer is larger than {limit // (1024 * 1024)} MB", reason="size")
            return Fetched(data, reply.headers.get_content_type(), reply.headers.get_content_charset(), reply.geturl())
    except FetchError:
        raise
    except urllib.error.HTTPError as exc:
        raise FetchError(f"the site answered {exc.code}", status=exc.code) from exc
    except (TimeoutError, socket.timeout) as exc:
        raise FetchError(f"the site did not answer in {seconds:g} seconds", reason="timeout") from exc
    except (urllib.error.URLError, OSError, ValueError) as exc:
        reason = getattr(exc, "reason", exc)
        if isinstance(reason, (TimeoutError, socket.timeout)):
            raise FetchError(f"the site did not answer in {seconds:g} seconds", reason="timeout") from exc
        raise FetchError("the address could not be reached", reason="unreachable", detail=str(reason)) from exc
