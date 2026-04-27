import pytest

from src.mining_dispatcher.network import normalize_url, parse_pool_url


def test_parse_pool_url_plain() -> None:
    host, port = parse_pool_url("etc.2miners.com:1010")
    assert host == "etc.2miners.com"
    assert port == 1010


def test_parse_pool_url_with_scheme() -> None:
    host, port = parse_pool_url("stratum+tcp://kp.unmineable.com:3333")
    assert host == "kp.unmineable.com"
    assert port == 3333


def test_parse_pool_url_with_stratum2_scheme() -> None:
    host, port = parse_pool_url("stratum2+tcp://v2.stratum.braiins.com:3336")
    assert host == "v2.stratum.braiins.com"
    assert port == 3336


def test_parse_pool_url_invalid() -> None:
    with pytest.raises(ValueError):
        parse_pool_url("invalid_url_without_port")


def test_normalize_url_adds_scheme() -> None:
    assert normalize_url("etc.2miners.com:1010") == "stratum+tcp://etc.2miners.com:1010"


def test_normalize_url_preserves_scheme() -> None:
    url = "stratum+ssl://pool.supportxmr.com:443"
    assert normalize_url(url) == url
