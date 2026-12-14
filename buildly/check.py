"""Deterministic deployment readiness checks."""
import subprocess
from pathlib import Path
from typing import Optional
from .detect import collect_project_context


def run_checks(ctx: Optional[dict] = None) -> list:
    if ctx is None:
        ctx = collect_project_context()

    checks = []

    def ok(msg):
        checks.append({"status": "ok", "message": msg})

    def warn(msg):
        checks.append({"status": "warn", "message": msg})

    def fail(msg):
        checks.append({"status": "fail", "message": msg})

    # Git check
    try:
        subprocess.check_output(["git", "rev-parse", "--git-dir"], stderr=subprocess.DEVNULL)
        ok("Git repo detected")
    except Exception:
        fail("Not a git repository — run 'git init'")

    # Framework
    if ctx["framework"] != "unknown":
        ok(f"{ctx['framework'].capitalize()} app detected")
    else:
        warn("App type could not be detected — check project structure")

    # Commands
    if ctx["build_command"]:
        ok(f"Build command found: {ctx['build_command']}")
    else:
        warn("No build command detected")

    if ctx["dev_command"]:
        ok(f"Dev command found: {ctx['dev_command']}")
    else:
        warn("No dev command detected")

    # Env vars
    if ctx["has_env_example"]:
        ok(".env.example found")
    else:
        warn(".env.example missing — add one to document required env vars")

    # Check for secrets in common env var names
    if ctx["database"] == "supabase":
        env_vars = ctx.get("env_vars", [])
        documented = [v for v in env_vars if "SUPABASE" in v.upper()]
        if not documented:
            warn("Supabase detected but no SUPABASE_* vars in .env.example")

    # Committed .env check
    try:
        result = subprocess.check_output(
            ["git", "ls-files", ".env"], stderr=subprocess.DEVNULL
        ).decode().strip()
        if result:
            fail(".env is committed to git — remove it immediately and add to .gitignore")
        else:
            ok(".env is not committed")
    except Exception:
        pass

    # Dockerfile
    if ctx["has_dockerfile"]:
        ok("Dockerfile found")
    else:
        fail("Dockerfile missing — run 'buildly fix-plan' to generate one")

    # Tests
    if ctx["has_tests"]:
        ok("Tests detected")
    else:
        warn("No test configuration detected")

    # Dependencies installed
    _check_dependencies(ctx, ok, warn, fail)

    return checks


def _check_dependencies(ctx, ok, warn, fail):
    framework = ctx["framework"]
    pm = ctx["package_manager"]

    if framework in ("vite", "nextjs", "react", "node"):
        if not Path("node_modules").exists():
            warn(f"node_modules missing — run '{pm} install'")
        else:
            ok("node_modules present")
    elif framework in ("django", "fastapi", "python"):
        has_venv = any(
            Path(p).exists()
            for p in ("venv", ".venv", "env", ".env_py")
        )
        if not has_venv:
            warn("No Python virtual environment detected")
        else:
            ok("Python virtual environment found")
