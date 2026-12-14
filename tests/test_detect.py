"""Tests for project type detection."""
import json
import pytest
from pathlib import Path
from unittest.mock import patch
from buildly.detect import (
    detect_framework,
    detect_language,
    detect_package_manager,
    detect_build_command,
    detect_dev_command,
    detect_port,
    detect_database,
    detect_git_info,
    detect_env_vars,
    collect_project_context,
)


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


def _pkg(deps=None, dev_deps=None, scripts=None):
    data = {
        "dependencies": deps or {},
        "devDependencies": dev_deps or {},
        "scripts": scripts or {},
    }
    Path("package.json").write_text(json.dumps(data))


# ── Framework detection ────────────────────────────────────────────────────

def test_detect_vite_via_devdep():
    _pkg(dev_deps={"vite": "5.0.0"})
    assert detect_framework() == "vite"


def test_detect_vite_via_config_file():
    _pkg()
    Path("vite.config.js").write_text("")
    assert detect_framework() == "vite"


def test_detect_nextjs_via_config_file():
    _pkg()
    Path("next.config.js").write_text("module.exports = {}")
    assert detect_framework() == "nextjs"


def test_detect_nextjs_prefers_over_vite():
    _pkg(dev_deps={"vite": "5.0.0"})
    Path("next.config.js").write_text("")
    assert detect_framework() == "nextjs"


def test_detect_react_via_dep():
    _pkg(deps={"react": "18.0.0"})
    assert detect_framework() == "react"


def test_detect_fastapi():
    Path("main.py").write_text("from fastapi import FastAPI\napp = FastAPI()")
    assert detect_framework() == "fastapi"


def test_detect_fastapi_lowercase():
    Path("main.py").write_text("import fastapi\napp = fastapi.FastAPI()")
    assert detect_framework() == "fastapi"


def test_detect_django():
    Path("manage.py").write_text("# django")
    assert detect_framework() == "django"


def test_detect_node_via_package_scripts():
    _pkg(scripts={"start": "node index.js"})
    assert detect_framework() == "node"


def test_detect_static_html_no_package():
    Path("index.html").write_text("<html></html>")
    assert detect_framework() == "static"


def test_detect_python_via_requirements():
    Path("requirements.txt").write_text("requests\n")
    assert detect_framework() == "python"


def test_detect_docker_only():
    Path("Dockerfile").write_text("FROM ubuntu")
    assert detect_framework() == "docker"


def test_detect_unknown_empty_dir():
    assert detect_framework() == "unknown"


# ── Language detection ─────────────────────────────────────────────────────

def test_language_javascript():
    _pkg()
    assert detect_language() == "javascript"


def test_language_python_requirements():
    Path("requirements.txt").write_text("requests\n")
    assert detect_language() == "python"


def test_language_python_pyproject():
    Path("pyproject.toml").write_text("[tool.poetry]\n")
    assert detect_language() == "python"


def test_language_python_manage():
    Path("manage.py").write_text("")
    assert detect_language() == "python"


def test_language_unknown():
    assert detect_language() == "unknown"


# ── Package manager detection ──────────────────────────────────────────────

def test_pm_pnpm():
    Path("pnpm-lock.yaml").write_text("")
    assert detect_package_manager() == "pnpm"


def test_pm_yarn():
    Path("yarn.lock").write_text("")
    assert detect_package_manager() == "yarn"


def test_pm_npm_lock():
    Path("package-lock.json").write_text("{}")
    assert detect_package_manager() == "npm"


def test_pm_npm_package_json():
    _pkg()
    assert detect_package_manager() == "npm"


def test_pm_pipenv():
    Path("Pipfile").write_text("[packages]\n")
    assert detect_package_manager() == "pipenv"


def test_pm_pip_requirements():
    Path("requirements.txt").write_text("requests\n")
    assert detect_package_manager() == "pip"


def test_pm_pip_pyproject():
    Path("pyproject.toml").write_text("")
    assert detect_package_manager() == "pip"


def test_pm_unknown():
    assert detect_package_manager() == "unknown"


# ── Build & dev commands ───────────────────────────────────────────────────

def test_build_command_npm():
    _pkg(scripts={"build": "vite build"})
    assert detect_build_command() == "npm run build"


def test_build_command_pnpm():
    Path("pnpm-lock.yaml").write_text("")
    _pkg(scripts={"build": "vite build"})
    assert detect_build_command() == "pnpm run build"


def test_build_command_django():
    Path("manage.py").write_text("")
    assert "collectstatic" in detect_build_command()


def test_build_command_empty_when_none():
    assert detect_build_command() == ""


def test_dev_command_npm_dev():
    _pkg(scripts={"dev": "vite"})
    assert detect_dev_command() == "npm run dev"


def test_dev_command_npm_start_fallback():
    _pkg(scripts={"start": "node index.js"})
    assert detect_dev_command() == "npm run start"


def test_dev_command_django():
    Path("manage.py").write_text("")
    assert "runserver" in detect_dev_command()


def test_dev_command_fastapi():
    Path("main.py").write_text("from fastapi import FastAPI")
    assert "uvicorn" in detect_dev_command()


# ── Port detection ─────────────────────────────────────────────────────────

def test_port_vite():
    _pkg(dev_deps={"vite": "5.0.0"})
    assert detect_port() == 5173


def test_port_nextjs():
    _pkg()
    Path("next.config.js").write_text("")
    assert detect_port() == 3000


def test_port_fastapi():
    Path("main.py").write_text("from fastapi import FastAPI")
    assert detect_port() == 8000


def test_port_django():
    Path("manage.py").write_text("")
    assert detect_port() == 8000


# ── Database detection ─────────────────────────────────────────────────────

def test_database_supabase_via_dep():
    _pkg(deps={"@supabase/supabase-js": "2.0.0"})
    assert detect_database() == "supabase"


def test_database_postgresql_via_requirements():
    Path("requirements.txt").write_text("psycopg2-binary==2.9\n")
    assert detect_database() == "postgresql"


def test_database_mysql_via_requirements():
    Path("requirements.txt").write_text("mysqlclient==2.1\n")
    assert detect_database() == "mysql"


def test_database_unknown():
    assert detect_database() == "unknown"


# ── Env vars detection ─────────────────────────────────────────────────────

def test_env_vars_from_example():
    Path(".env.example").write_text(
        "SUPABASE_URL=\nSUPABASE_ANON_KEY=\n# comment\n"
    )
    vars_ = detect_env_vars()
    assert "SUPABASE_URL" in vars_
    assert "SUPABASE_ANON_KEY" in vars_


def test_env_vars_ignores_comments():
    Path(".env.example").write_text("# this is a comment\nMY_VAR=value\n")
    vars_ = detect_env_vars()
    assert vars_ == ["MY_VAR"]


def test_env_vars_empty_when_no_file():
    assert detect_env_vars() == []


# ── collect_project_context ────────────────────────────────────────────────

def test_collect_project_context_returns_expected_keys():
    _pkg(dev_deps={"vite": "5.0.0"}, scripts={"build": "vite build", "dev": "vite"})
    ctx = collect_project_context()
    required_keys = [
        "framework", "language", "package_manager", "build_command",
        "dev_command", "port", "database", "git", "env_vars",
        "has_dockerfile", "has_docker_compose", "has_tests",
        "has_env_example", "project_name",
    ]
    for key in required_keys:
        assert key in ctx, f"Missing key: {key}"


def test_collect_project_context_project_name(tmp_path):
    ctx = collect_project_context()
    assert ctx["project_name"] == tmp_path.name


def test_collect_project_context_dockerfile_flag():
    Path("Dockerfile").write_text("FROM ubuntu")
    ctx = collect_project_context()
    assert ctx["has_dockerfile"] is True


def test_collect_project_context_no_dockerfile():
    ctx = collect_project_context()
    assert ctx["has_dockerfile"] is False


def test_collect_context_env_example_flag():
    Path(".env.example").write_text("VAR=\n")
    ctx = collect_project_context()
    assert ctx["has_env_example"] is True
