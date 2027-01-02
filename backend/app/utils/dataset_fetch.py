"""Stdlib-only HTTPS dataset fetching with SHA-256 verification and SSRF guards."""

import hashlib
import hmac
import math
import re
import urllib.request
from typing import Optional
from urllib.parse import urlsplit

UCI_CLEVELAND_URL = (
    "https://archive.ics.uci.edu/ml/machine-learning-databases/"
    "heart-disease/processed.cleveland.data"
)
UCI_CLEVELAND_SHA256 = (
    "a74b7efa387bc9d108d7d0115d831fe9b414b29ae7124f331b622b4efa0427c8"
)
DEFAULT_ALLOWED_DATASET_HOSTS = frozenset({"archive.ics.uci.edu"})
_SHA256_HEX_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")


def _sanitize_url_for_log(url: str) -> str:
    """Format scheme://host[:port]/path without userinfo, query, fragment, or control chars."""
    if not isinstance(url, str):
        return "<invalid-url>"
    try:
        parsed = urlsplit(url)
    except ValueError:
        return "<invalid-url>"
    scheme = _CONTROL_CHARS_RE.sub("", parsed.scheme)
    host = _CONTROL_CHARS_RE.sub("", parsed.hostname or "")
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    port_suffix = ""
    try:
        if parsed.port and parsed.port != 443:
            port_suffix = f":{parsed.port}"
    except ValueError:
        port_suffix = ""
    safe_path = _CONTROL_CHARS_RE.sub("", parsed.path)
    return f"{scheme}://{host}{port_suffix}{safe_path}"


def _validate_dataset_url(
    url: str,
    allowed_hosts: frozenset[str],
) -> tuple[str, str, int, str]:
    """Validate HTTPS scheme, host allowlist, port, control chars, and absence of userinfo."""
    if not isinstance(url, str) or not url or url != url.strip():
        raise ValueError("Dataset URL must be a non-empty string without outer whitespace")
    if _CONTROL_CHARS_RE.search(url):
        raise ValueError("Dataset URL must not contain control characters")

    parsed = urlsplit(url)
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower()
    if scheme != "https" or not host:
        raise ValueError("Dataset URL must use https:// with a valid hostname")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("Dataset URL must not contain embedded credentials")
    try:
        port = parsed.port
    except ValueError:
        raise ValueError("Dataset URL must use default HTTPS port 443") from None
    if port not in (None, 443):
        raise ValueError("Dataset URL must use default HTTPS port 443")
    if host not in allowed_hosts:
        safe_host = _CONTROL_CHARS_RE.sub("", host)
        raise ValueError(f"Dataset host is not in allowlist: {safe_host}")
    return scheme, host, port or 443, parsed.path


class _HttpsOnlyRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Reject non-HTTPS, credentialed, non-443, or non-allowlisted redirects."""

    def __init__(self, allowed_hosts: frozenset[str] = DEFAULT_ALLOWED_DATASET_HOSTS):
        super().__init__()
        self.allowed_hosts = allowed_hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        try:
            _validate_dataset_url(newurl, self.allowed_hosts)
            if _is_canonical_uci_cleveland(newurl):
                parsed = urlsplit(newurl)
                if parsed.query or parsed.fragment or "?" in newurl or "#" in newurl:
                    raise ValueError(
                        "Canonical UCI dataset URL must not include query or fragment"
                    )
        except ValueError:
            raise ValueError(
                f"Refusing redirect target: {_sanitize_url_for_log(newurl)}"
            ) from None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _is_canonical_uci_cleveland(url: str) -> bool:
    if not isinstance(url, str) or url != url.strip() or _CONTROL_CHARS_RE.search(url):
        return False
    parsed = urlsplit(url)
    try:
        port = parsed.port
    except ValueError:
        return False
    return (
        parsed.scheme.lower() == "https"
        and (parsed.hostname or "").lower() == "archive.ics.uci.edu"
        and port in (None, 443)
        and parsed.path
        == "/ml/machine-learning-databases/heart-disease/processed.cleveland.data"
    )


def fetch_verified_csv_bytes(
    data_url: str,
    expected_sha256: Optional[str] = None,
    max_bytes: int = 1_048_576,
    timeout: int = 30,
    allowed_hosts: frozenset[str] = DEFAULT_ALLOWED_DATASET_HOSTS,
) -> bytes:
    """Download CSV bytes over allowlisted HTTPS with size cap and SHA-256 verification."""
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes < 1:
        raise ValueError("max_bytes must be a positive integer")
    if (
        isinstance(timeout, bool)
        or not isinstance(timeout, (int, float))
        or not math.isfinite(timeout)
        or timeout <= 0
    ):
        raise ValueError("timeout must be a positive finite number")

    normalized_hosts = frozenset(h.lower() for h in allowed_hosts)
    _validate_dataset_url(data_url, normalized_hosts)

    is_uci = _is_canonical_uci_cleveland(data_url)
    if is_uci and ("?" in data_url or "#" in data_url):
        raise ValueError("Canonical UCI dataset URL must not include query or fragment")

    resolved_sha256 = (
        UCI_CLEVELAND_SHA256 if (expected_sha256 is None and is_uci) else expected_sha256
    )
    if not isinstance(resolved_sha256, str) or not _SHA256_HEX_RE.fullmatch(
        resolved_sha256
    ):
        raise ValueError("expected_sha256 must be a 64-character hex digest")

    opener = urllib.request.build_opener(_HttpsOnlyRedirectHandler(normalized_hosts))
    with opener.open(data_url, timeout=timeout) as response:
        payload = response.read(max_bytes + 1)
    if len(payload) > max_bytes:
        raise ValueError(f"Dataset download exceeded {max_bytes} bytes limit")

    actual_sha256 = hashlib.sha256(payload).hexdigest()
    if not hmac.compare_digest(actual_sha256, resolved_sha256.lower()):
        raise ValueError("Dataset SHA-256 verification failed")

    return payload
