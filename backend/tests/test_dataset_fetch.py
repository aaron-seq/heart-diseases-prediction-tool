"""Unit tests for stdlib-only HTTPS dataset fetch and SSRF/SHA-256 guards."""

import hashlib
from unittest.mock import MagicMock, patch

import pytest

from app.utils.dataset_fetch import (
    UCI_CLEVELAND_URL,
    _HttpsOnlyRedirectHandler,
    _sanitize_url_for_log,
    fetch_verified_csv_bytes,
)


def _mock_opener(payload: bytes) -> MagicMock:
    response = MagicMock()
    response.__enter__.return_value = response
    response.__exit__.return_value = False
    response.read.return_value = payload
    opener = MagicMock()
    opener.open.return_value = response
    return opener


def test_rejects_non_https_and_bad_urls():
    with pytest.raises(ValueError, match="https://"):
        fetch_verified_csv_bytes("http://archive.ics.uci.edu/data.csv", "a" * 64)
    with pytest.raises(ValueError, match="hostname"):
        fetch_verified_csv_bytes("https:///no-host.csv", "a" * 64)
    with pytest.raises(ValueError, match="embedded credentials"):
        fetch_verified_csv_bytes("https://u:p@archive.ics.uci.edu/x.csv", "a" * 64)
    with pytest.raises(ValueError, match="port 443"):
        fetch_verified_csv_bytes("https://archive.ics.uci.edu:8443/x.csv", "a" * 64)
    with pytest.raises(ValueError, match="port 443"):
        fetch_verified_csv_bytes("https://archive.ics.uci.edu:secret/x.csv", "a" * 64)
    with pytest.raises(ValueError, match="port 443"):
        fetch_verified_csv_bytes("https://archive.ics.uci.edu:99999/x.csv", "a" * 64)
    for blocked in (
        "https://127.0.0.1/x.csv",
        "https://[::1]/x.csv",
        "https://archive.ics.uci.edu./x.csv",
    ):
        with pytest.raises(ValueError, match="allowlist"):
            fetch_verified_csv_bytes(blocked, "a" * 64)


@pytest.mark.parametrize(
    "bad_url",
    [
        f" {UCI_CLEVELAND_URL}",
        f"{UCI_CLEVELAND_URL} ",
        "https://archive.ics.uci.edu/x\r\n.csv",
        "https://archive.ics.uci.edu/\tfoo.csv",
        "https://archive.ics.uci.edu/\x00foo.csv",
        "https://archive.ics.uci.edu/\x1bfoo.csv",
    ],
)
def test_rejects_outer_whitespace_and_control_chars(bad_url):
    with patch("urllib.request.build_opener") as build_opener:
        with pytest.raises(ValueError, match="whitespace|control characters"):
            fetch_verified_csv_bytes(bad_url, "a" * 64)
    build_opener.assert_not_called()


def test_rejects_bool_and_non_positive_max_bytes_and_timeout():
    for bad in (True, False, 0, -5):
        with pytest.raises(ValueError, match="positive integer"):
            fetch_verified_csv_bytes(UCI_CLEVELAND_URL, max_bytes=bad)
    for bad_timeout in (True, False, 0, -1, float("nan"), float("inf"), None):
        with pytest.raises(ValueError, match="positive finite number"):
            fetch_verified_csv_bytes(UCI_CLEVELAND_URL, timeout=bad_timeout)


def test_canonical_uci_url_rejects_query_and_fragment_and_matches_case_port():
    for suffix in ("?foo=1", "#frag", "?", "#"):
        with pytest.raises(ValueError, match="query or fragment"):
            fetch_verified_csv_bytes(f"{UCI_CLEVELAND_URL}{suffix}")

    upper_port_url = UCI_CLEVELAND_URL.replace(
        "https://archive.ics.uci.edu/",
        "HTTPS://ARCHIVE.ICS.UCI.EDU:443/",
    )
    opener = _mock_opener(b"not-the-right-bytes")
    with patch("urllib.request.build_opener", return_value=opener):
        with pytest.raises(ValueError, match="SHA-256 verification failed"):
            fetch_verified_csv_bytes(upper_port_url)


@pytest.mark.parametrize("bad_sha", [None, "", "abc", "g" * 64, "é" * 64])
def test_rejects_missing_malformed_or_non_ascii_sha256_before_download(bad_sha):
    with patch("urllib.request.build_opener") as build_opener:
        with pytest.raises(ValueError, match="64-character hex digest"):
            fetch_verified_csv_bytes(
                "https://archive.ics.uci.edu/other.csv",
                expected_sha256=bad_sha,
            )
    build_opener.assert_not_called()


def test_accepts_verified_payload_and_enforces_size_cap_and_timeout():
    sample = b"1,2,3\n4,5,6\n"
    digest = hashlib.sha256(sample).hexdigest()
    opener = _mock_opener(sample)
    with patch("urllib.request.build_opener", return_value=opener):
        result = fetch_verified_csv_bytes(
            "https://archive.ics.uci.edu/other.csv",
            expected_sha256=digest,
            max_bytes=len(sample),
            timeout=15,
        )
    assert result == sample
    opener.open.assert_called_once_with(
        "https://archive.ics.uci.edu/other.csv", timeout=15
    )

    big_opener = _mock_opener(b"x" * 11)
    with patch("urllib.request.build_opener", return_value=big_opener):
        with pytest.raises(ValueError, match="exceeded 10 bytes"):
            fetch_verified_csv_bytes(
                "https://archive.ics.uci.edu/other.csv",
                expected_sha256=digest,
                max_bytes=10,
            )


def test_redirect_handler_rejects_bad_targets_and_malformed_port_without_leak():
    handler = _HttpsOnlyRedirectHandler()
    for bad_target in (
        "http://archive.ics.uci.edu/data.csv?token=secret",
        "https://evil.example/data.csv?token=secret",
        "https://u:p@archive.ics.uci.edu/data.csv",
        "https://archive.ics.uci.edu:8443/data.csv",
        "https://archive.ics.uci.edu:secret/data.csv",
        "https://archive.ics.uci.edu:99999/data.csv",
        "https://[::1",
        f"{UCI_CLEVELAND_URL}?token=secret",
        f"{UCI_CLEVELAND_URL}#frag",
    ):
        with pytest.raises(ValueError, match="Refusing redirect target") as exc_info:
            handler.redirect_request(None, None, 302, "Found", {}, bad_target)
        assert "secret" not in str(exc_info.value)
        assert "u:p" not in str(exc_info.value)


def test_sanitize_url_for_log_strips_sensitive_parts_and_handles_edge_cases():
    cleaned = _sanitize_url_for_log(
        "https://u:p@archive.ics.uci.edu:8443/a\r\nb?token=xyz#frag"
    )
    assert cleaned == "https://archive.ics.uci.edu:8443/ab"
    assert _sanitize_url_for_log("https://[::1]:8443/x") == "https://[::1]:8443/x"
    assert "secret" not in _sanitize_url_for_log("https://archive.ics.uci.edu:secret/x")
    assert _sanitize_url_for_log("https://[::1") == "<invalid-url>"
    assert _sanitize_url_for_log(None) == "<invalid-url>"  # type: ignore[arg-type]
