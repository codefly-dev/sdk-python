import pytest

from codefly_sdk import codefly


def test_listen_host_follows_the_current_launch(monkeypatch):
    monkeypatch.delenv("CODEFLY_LISTEN_HOST", raising=False)
    assert codefly.listen_host() is None
    monkeypatch.setenv("CODEFLY_LISTEN_HOST", "127.0.0.1")
    assert codefly.listen_host() == "127.0.0.1"
    assert codefly.listen_host({}) is None
    assert codefly.listen_host({"CODEFLY_LISTEN_HOST": "127.0.0.2"}) == "127.0.0.2"


@pytest.mark.parametrize("host", ["", " ", "localhost", "::1", "0.0.0.0", "192.0.2.1", "127.0.0.1:80"])
def test_invalid_listen_host_cannot_fall_back_to_the_container_default(host):
    with pytest.raises(ValueError, match="CODEFLY_LISTEN_HOST must be an IPv4 loopback address"):
        codefly.listen_host({"CODEFLY_LISTEN_HOST": host})
