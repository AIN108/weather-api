"""itscseoul.py가 allbase 서버로 보낼 때 선택형 API 토큰(ALLBASE_API_TOKEN)을 헤더로 붙이는지 확인한다."""
import pytest
import requests
from conftest import ULTRA_OK, FakeResponse


def _capture_post(run_script, monkeypatch):
    namespace, _ = run_script("itscseoul.py", [FakeResponse(ULTRA_OK)], ticks=0)
    calls = []

    def fake_post(url, json=None, timeout=None, **kwargs):
        calls.append({"url": url, "json": json, **kwargs})
        return FakeResponse(b"{}")

    monkeypatch.setattr(requests, "post", fake_post)
    namespace["get_weather"]()
    assert len(calls) == 1
    return calls[0]


def test_token_header_is_sent_when_env_is_set(run_script, monkeypatch):
    monkeypatch.setenv("ALLBASE_API_TOKEN", "test-token")
    call = _capture_post(run_script, monkeypatch)
    assert call["headers"] == {"X-Allbase-Token": "test-token"}
    assert call["json"]["weather"] == "맑음"


@pytest.mark.parametrize("value", [None, ""])
def test_no_token_header_without_env(run_script, monkeypatch, value):
    # 설정하지 않으면(또는 빈 값이면) 기존과 같이 헤더 없이 보낸다
    if value is None:
        monkeypatch.delenv("ALLBASE_API_TOKEN", raising=False)
    else:
        monkeypatch.setenv("ALLBASE_API_TOKEN", value)
    call = _capture_post(run_script, monkeypatch)
    assert "X-Allbase-Token" not in (call.get("headers") or {})


@pytest.mark.parametrize("value", ["  test-token  ", "test-token\n", "\ttest-token\r\n"])
def test_token_is_stripped(run_script, monkeypatch, value):
    # 셸·파일에서 읽은 값에 붙은 앞뒤 공백·줄바꿈은 제거한다 (줄바꿈이 있으면 requests가 InvalidHeader를 냄)
    monkeypatch.setenv("ALLBASE_API_TOKEN", value)
    call = _capture_post(run_script, monkeypatch)
    assert call["headers"] == {"X-Allbase-Token": "test-token"}


@pytest.mark.parametrize("value", [" ", "\n", " \t \r\n"])
def test_whitespace_only_token_is_treated_as_unset(run_script, monkeypatch, value):
    monkeypatch.setenv("ALLBASE_API_TOKEN", value)
    call = _capture_post(run_script, monkeypatch)
    assert "X-Allbase-Token" not in (call.get("headers") or {})
