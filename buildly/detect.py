"""Project type detection."""
import os
import json
from pathlib import Path


def _read_json(path: str) -> dict:
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return {}


def _file_exists(*names) -> bool:
    return any(Path(n).exists() for n in names)


def detect_framework() -> str:
    pkg = _read_json("package.json")
    deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}

    if _file_exists("next.config.js", "next.config.ts", "next.config.mjs"):
        return "nextjs"
    if "vite" in deps or _file_exists("vite.config.js", "vite.config.ts"):
        return "vite"
    if "react" in deps:
        return "react"
    if _file_exists("main.py"):
        content = Path("main.py").read_text()
        if "FastAPI" in content or "fastapi" in content:
            return "fastapi"
    if _file_exists("manage.py"):
        return "django"
    if _file_exists("package.json"):
        scripts = pkg.get("scripts", {})
        if "start" in scripts or "dev" in scripts:
            return "node"
    if _file_exists("index.html") and not _file_exists("package.json"):
        return "static"
    if _file_exists("Dockerfile", "docker-compose.yml", "docker-compose.yaml"):
        return "docker"
    if _file_exists("requirements.txt", "pyproject.toml", "setup.py"):
        return "python"
    return "unknown"


def detect_language() -> str:
    if _file_exists("package.json"):
        return "javascript"
    if _file_exists("requirements.txt", "pyproject.toml", "setup.py", "manage.py", "main.py"):
        return "python"
    if _file_exists("go.mod"):
        return "go"
    if _file_exists("Cargo.toml"):
        return "rust"
    return "unknown"


def detect_package_manager() -> str:
    if _file_exists("pnpm-lock.yaml"):
        return "pnpm"
    if _file_exists("yarn.lock"):
        return "yarn"
    if _file_exists("package-lock.json", "package.json"):
        return "npm"
    if _file_exists("Pipfile"):
        return "pipenv"
    if _file_exists("pyproject.toml"):
        return "pip"
    if _file_exists("requirements.txt"):
        return "pip"
    return "unknown"


def detect_build_command() -> str:
    pkg = _read_json("package.json")
    scripts = pkg.get("scripts", {})
    for key in ("build",):
        if key in scripts:
            pm = detect_package_manager()
            runner = "pnpm" if pm == "pnpm" else ("yarn" if pm == "yarn" else "npm")
            return f"{runner} run {key}"
    if _file_exists("manage.py"):
        return "python manage.py collectstatic --noinput"
    return ""


def detect_dev_command() -> str:
    pkg = _read_json("package.json")
    scripts = pkg.get("scripts", {})
    for key in ("dev", "start"):
        if key in scripts:
            pm = detect_package_manager()
            runner = "pnpm" if pm == "pnpm" else ("yarn" if pm == "yarn" else "npm")
            return f"{runner} run {key}"
    if _file_exists("manage.py"):
        return "python manage.py runserver"
    if _file_exists("main.py"):
        return "uvicorn main:app --reload"
    return ""


def detect_port() -> int:
    framework = detect_framework()
    ports = {
        "nextjs": 3000,
        "vite": 5173,
        "react": 3000,
        "fastapi": 8000,
        "django": 8000,
        "node": 3000,
        "static": 8080,
    }
    return ports.get(framework, 8080)


def detect_database() -> str:
    if _file_exists("supabase/.gitkeep", "supabase/config.toml"):
        return "supabase"
    pkg = _read_json("package.json")
    deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
    if "@supabase/supabase-js" in deps:
        return "supabase"
    if _file_exists("requirements.txt"):
        reqs = Path("requirements.txt").read_text()
        if "psycopg2" in reqs or "asyncpg" in reqs:
            return "postgresql"
        if "mysqlclient" in reqs or "aiomysql" in reqs:
            return "mysql"
    return "unknown"


def detect_git_info() -> dict:
    info = {}
    try:
        import subprocess
        info["repo_url"] = subprocess.check_output(
            ["git", "remote", "get-url", "origin"], stderr=subprocess.DEVNULL
        ).decode().strip()
    except Exception:
        info["repo_url"] = ""
    try:
        import subprocess
        info["branch"] = subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"], stderr=subprocess.DEVNULL
        ).decode().strip()
        info["commit"] = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], stderr=subprocess.DEVNULL
        ).decode().strip()
    except Exception:
        info["branch"] = ""
        info["commit"] = ""
    return info


def detect_env_vars() -> list:
    """Return list of referenced env var names from .env.example or source files."""
    vars_found = set()
    for fname in (".env.example", ".env.sample"):
        if Path(fname).exists():
            for line in Path(fname).read_text().splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    vars_found.add(line.split("=")[0].strip())
    return sorted(vars_found)


def collect_project_context() -> dict:
    framework = detect_framework()
    return {
        "framework": framework,
        "language": detect_language(),
        "package_manager": detect_package_manager(),
        "build_command": detect_build_command(),
        "dev_command": detect_dev_command(),
        "port": detect_port(),
        "database": detect_database(),
        "git": detect_git_info(),
        "env_vars": detect_env_vars(),
        "has_dockerfile": _file_exists("Dockerfile"),
        "has_docker_compose": _file_exists("docker-compose.yml", "docker-compose.yaml"),
        "has_tests": _file_exists("tests/", "test/", "pytest.ini", "jest.config.js"),
        "has_env_example": _file_exists(".env.example", ".env.sample"),
        "project_name": Path.cwd().name,
    }
