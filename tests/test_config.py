import json, os, time
from pathlib import Path
from app import config


def test_settings_paths_exist():
    for k in ("taxonomy", "resources", "resource_cards", "escalation_contacts"):
        assert (config.ROOT / config.SETTINGS[k]).exists(), k
    assert config.SETTINGS["requests_per_minute"] <= 35
    assert json.loads((config.ROOT / config.SETTINGS["taxonomy"]).read_text())["categories"]


def test_load_env_keeps_existing(tmp_path, monkeypatch):
    p = tmp_path / ".env"
    p.write_text("# comment\nG2_A='one'\nG2_B=two\n\n")
    monkeypatch.setenv("G2_B", "set")
    monkeypatch.delenv("G2_A", raising=False)
    config.load_env(p)
    assert os.environ["G2_A"] == "one" and os.environ["G2_B"] == "set"


def test_rate_spaces_calls():
    r = config.Rate(rpm=600)  # 0.1 s gap
    t = time.monotonic()
    for _ in range(4):
        r.wait()
    assert time.monotonic() - t >= 0.29


def test_env_and_keys_ignored():
    ignored = (config.ROOT / ".gitignore").read_text().split()
    assert ".env" in ignored


def test_chat_is_throttled(monkeypatch):
    calls = []
    monkeypatch.setattr(config, "RATE", type("R", (), {"wait": lambda self: calls.append("wait") or 0.0})())
    fake = type("C", (), {})()
    fake.chat = type("X", (), {})(); fake.chat.completions = type("Y", (), {"create": lambda self, **kw: calls.append(kw["model"]) or type("Resp", (), {})()})()
    assert config.chat(fake, [{"role": "user", "content": "hi"}]).throttle_wait_s == 0.0
    assert calls == ["wait", config.SETTINGS["model"]]
