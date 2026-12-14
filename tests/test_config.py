"""Tests for config load/save helpers."""
import pytest
import yaml
from buildly.config import (
    load_config, save_config, load_deploy, save_deploy,
    config_dir, config_path, deploy_path, is_initialized,
)


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


def test_is_initialized_false_when_missing():
    assert is_initialized() is False


def test_is_initialized_true_after_save():
    save_config({"version": "4.0.0"})
    assert is_initialized() is True


def test_load_config_empty_when_missing():
    assert load_config() == {}


def test_save_and_load_config_round_trip():
    data = {"ai": {"provider": "ollama", "model": "qwen2.5-coder:7b"}, "version": "4.0.0"}
    save_config(data)
    loaded = load_config()
    assert loaded["ai"]["provider"] == "ollama"
    assert loaded["version"] == "4.0.0"


def test_save_config_creates_buildly_dir(tmp_path):
    assert not (tmp_path / ".buildly").exists()
    save_config({"x": 1})
    assert (tmp_path / ".buildly").exists()


def test_load_deploy_empty_when_missing():
    assert load_deploy() == {}


def test_save_and_load_deploy_round_trip():
    data = {"app": {"name": "my-app", "port": 8080}}
    save_deploy(data)
    loaded = load_deploy()
    assert loaded["app"]["name"] == "my-app"
    assert loaded["app"]["port"] == 8080


def test_config_path_location(tmp_path):
    assert str(config_path()) == ".buildly/config.yaml"


def test_deploy_path_location(tmp_path):
    assert str(deploy_path()) == "deploy.yaml"
