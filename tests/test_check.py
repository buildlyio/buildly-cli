"""Tests for deployment readiness checks."""
import pytest
from unittest.mock import patch, MagicMock
from buildly.check import run_checks

BASE_CTX = {
    "framework": "vite",
    "language": "javascript",
    "package_manager": "npm",
    "build_command": "npm run build",
    "dev_command": "npm run dev",
    "port": 5173,
    "database": "unknown",
    "git": {"repo_url": "https://github.com/test/repo", "branch": "main", "commit": "abc123"},
    "env_vars": [],
    "has_dockerfile": True,
    "has_docker_compose": False,
    "has_tests": True,
    "has_env_example": True,
    "project_name": "test-app",
}


def _git_ok(mock):
    """Make subprocess calls behave as if in a clean git repo with no committed .env."""
    def side_effect(cmd, **kwargs):
        if "rev-parse" in cmd:
            return b".git"
        if "ls-files" in cmd and ".env" in cmd:
            return b""  # .env not committed
        return b""
    mock.side_effect = side_effect


def test_all_ok_passes():
    with patch("subprocess.check_output") as m:
        _git_ok(m)
        checks = run_checks(BASE_CTX)
    statuses = {c["status"] for c in checks}
    assert "fail" not in statuses


def test_missing_dockerfile_is_fail():
    ctx = {**BASE_CTX, "has_dockerfile": False}
    with patch("subprocess.check_output") as m:
        _git_ok(m)
        checks = run_checks(ctx)
    fails = [c for c in checks if c["status"] == "fail"]
    assert any("Dockerfile" in c["message"] for c in fails)


def test_not_git_repo_is_fail():
    import subprocess
    with patch("subprocess.check_output", side_effect=subprocess.CalledProcessError(1, "git")):
        checks = run_checks(BASE_CTX)
    fails = [c for c in checks if c["status"] == "fail"]
    assert any("git" in c["message"].lower() for c in fails)


def test_committed_env_is_fail():
    def side_effect(cmd, **kwargs):
        if "rev-parse" in cmd:
            return b".git"
        if "ls-files" in cmd:
            return b".env"
        return b""
    with patch("subprocess.check_output", side_effect=side_effect):
        checks = run_checks(BASE_CTX)
    fails = [c for c in checks if c["status"] == "fail"]
    assert any(".env" in c["message"] for c in fails)


def test_missing_env_example_is_warn():
    ctx = {**BASE_CTX, "has_env_example": False}
    with patch("subprocess.check_output") as m:
        _git_ok(m)
        checks = run_checks(ctx)
    warns = [c for c in checks if c["status"] == "warn"]
    assert any(".env.example" in c["message"] for c in warns)


def test_unknown_framework_is_warn():
    ctx = {**BASE_CTX, "framework": "unknown"}
    with patch("subprocess.check_output") as m:
        _git_ok(m)
        checks = run_checks(ctx)
    warns = [c for c in checks if c["status"] == "warn"]
    assert any("detected" in c["message"].lower() for c in warns)


def test_missing_build_command_is_warn():
    ctx = {**BASE_CTX, "build_command": ""}
    with patch("subprocess.check_output") as m:
        _git_ok(m)
        checks = run_checks(ctx)
    warns = [c for c in checks if c["status"] == "warn"]
    assert any("build" in c["message"].lower() for c in warns)


def test_no_tests_is_warn():
    ctx = {**BASE_CTX, "has_tests": False}
    with patch("subprocess.check_output") as m:
        _git_ok(m)
        checks = run_checks(ctx)
    warns = [c for c in checks if c["status"] == "warn"]
    assert any("test" in c["message"].lower() for c in warns)


def test_supabase_without_documented_vars_is_warn():
    ctx = {**BASE_CTX, "database": "supabase", "env_vars": []}
    with patch("subprocess.check_output") as m:
        _git_ok(m)
        checks = run_checks(ctx)
    warns = [c for c in checks if c["status"] == "warn"]
    assert any("supabase" in c["message"].lower() for c in warns)


def test_supabase_with_documented_vars_no_warn():
    ctx = {**BASE_CTX, "database": "supabase", "env_vars": ["SUPABASE_URL", "SUPABASE_ANON_KEY"]}
    with patch("subprocess.check_output") as m:
        _git_ok(m)
        checks = run_checks(ctx)
    warns = [c for c in checks if c["status"] == "warn"]
    assert not any("supabase" in c["message"].lower() for c in warns)


def test_node_modules_missing_warns_for_js_project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    ctx = {**BASE_CTX, "framework": "vite", "package_manager": "npm"}
    with patch("subprocess.check_output") as m:
        _git_ok(m)
        checks = run_checks(ctx)
    warns = [c for c in checks if c["status"] == "warn"]
    assert any("node_modules" in c["message"] for c in warns)


def test_node_modules_ok_when_present(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "node_modules").mkdir()
    ctx = {**BASE_CTX, "framework": "vite", "package_manager": "npm"}
    with patch("subprocess.check_output") as m:
        _git_ok(m)
        checks = run_checks(ctx)
    oks = [c for c in checks if c["status"] == "ok"]
    assert any("node_modules" in c["message"] for c in oks)


def test_checks_return_list_of_dicts():
    with patch("subprocess.check_output") as m:
        _git_ok(m)
        checks = run_checks(BASE_CTX)
    assert isinstance(checks, list)
    for c in checks:
        assert "status" in c
        assert "message" in c
        assert c["status"] in ("ok", "warn", "fail")
