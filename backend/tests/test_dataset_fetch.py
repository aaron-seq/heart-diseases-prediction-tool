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
    with pytest.raises(ValueError, match="allowlist"):
        fetch_verified_csv_bytes("https://127.0.0.1/x.csv", "a" * 64)


def test_rejects_bool_and_non_positive_max_bytes():
    for bad in (True, False, 0, -5):
        with pytest.raises(ValueError, match="positive integer"):
            fetch_verified_csv_bytes(UCI_CLEVELAND_URL, max_bytes=bad)


def test_canonical_uci_url_rejects_query_and_fragment_and_matches_case_port():
    with pytest.raises(ValueError, match="query or fragment"):
        fetch_verified_csv_bytes(f"{UCI_CLEVELAND_URL}?foo=1")
    with pytest.raises(ValueError, match="query or fragment"):
        fetch_verified_csv_bytes(f"{UCI_CLEVELAND_URL}#frag")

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


def test_accepts_verified_payload_and_enforces_size_cap():
    sample = b"1,2,3\n4,5,6\n"
    digest = hashlib.sha256(sample).hexdigest()
    opener = _mock_opener(sample)
    with patch("urllib.request.build_opener", return_value=opener):
        result = fetch_verified_csv_bytes(
            "https://archive.ics.uci.edu/other.csv",
            expected_sha256=digest,
            max_bytes=len(sample),
        )
    assert result == sample
    opener.open.assert_called_once()

    big_opener = _mock_opener(b"x" * 11)
    with patch("urllib.request.build_opener", return_value=big_opener):
        with pytest.raises(ValueError, match="exceeded 10 bytes"):
            fetch_verified_csv_bytes(
                "https://archive.ics.uci.edu/other.csv",
                expected_sha256=digest,
                max_bytes=10,
            )


def test_redirect_handler_rejects_downgrade_and_non_allowlisted_host_without_query_leak():
    handler = _HttpsOnlyRedirectHandler()
    for bad_target in (
        "http://archive.ics.uci.edu/data.csv?token=secret",
        "https://evil.example/data.csv?token=secret",
        "https://u:p@archive.ics.uci.edu/data.csv",
        "https://archive.ics.uci.edu:8443/data.csv",
    ):
        with pytest.raises(ValueError, match="Refusing redirect target") as exc_info:
            handler.redirect_request(None, None, 302, "Found", {}, bad_target)
        assert "secret" not in str(exc_info.value)
        assert "u:p" not in str(exc_info.value)


def test_sanitize_url_for_log_strips_userinfo_query_fragment_and_control_chars():
    cleaned = _sanitize_url_for_log(
        "https://u:p@archive.ics.uci.edu:8443/a\r\nb?token=xyz#frag"
    )
    assert cleaned == "https://archive.ics.uci.edu:8443/ab"
