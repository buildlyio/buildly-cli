"""Buildly CLI — AI-guided local project and deployment assistant."""
import sys
import json
import click
from pathlib import Path

from .config import (
    load_config, save_config, load_deploy, save_deploy,
    config_dir, is_initialized, LABS_API_URL,
)
from .detect import collect_project_context
from .check import run_checks
from .context import write_context_files
from .monitor import check_url


# ─── Helpers ────────────────────────────────────────────────────────────────

def _echo_check(item: dict) -> None:
    icons = {"ok": "✓", "warn": "⚠", "fail": "✗"}
    colors = {"ok": "green", "warn": "yellow", "fail": "red"}
    icon = icons.get(item["status"], "?")
    color = colors.get(item["status"], "white")
    click.echo(click.style(f"{icon} {item['message']}", fg=color))


def _load_ai_provider():
    cfg = load_config()
    ai_cfg = cfg.get("ai", {})
    provider = ai_cfg.get("provider", "noop")
    model = ai_cfg.get("model", "qwen2.5-coder:7b")
    host = ai_cfg.get("host", "http://localhost:11434")

    if provider == "ollama":
        from .ai.ollama import OllamaProvider
        return OllamaProvider(host=host, model=model)
    elif provider == "claude-code":
        from .ai.claude_code import ClaudeCodeProvider
        return ClaudeCodeProvider()
    else:
        from .ai.noop import NoopProvider
        return NoopProvider()


def _default_deploy_yaml(ctx: dict) -> dict:
    return {
        "app": {
            "name": ctx["project_name"],
            "framework": ctx["framework"],
            "type": "web",
            "port": ctx["port"],
        },
        "build": {
            "command": ctx["build_command"],
            "output": "dist",
        },
        "run": {
            "command": ctx["dev_command"],
            "dev_command": ctx["dev_command"],
        },
        "env": {
            "required": ctx["env_vars"] or [],
        },
        "ai": {
            "provider": "ollama",
            "model": "qwen2.5-coder:7b",
            "host": "http://localhost:11434",
        },
        "deploy": {
            "default_target": "gcp",
            "targets": {
                "local": {"provider": "docker"},
                "gcp": {"provider": "cloud-run", "region": "us-west1"},
                "aws": {"provider": "app-runner", "region": "us-west-2"},
                "digitalocean": {"provider": "app-platform", "region": "sfo3"},
            },
        },
        "monitoring": {
            "health_path": "/",
            "expected_status": 200,
        },
        "buildly": {
            "labs_project_id": None,
            "environment": "dev",
        },
    }


# ─── CLI Group ───────────────────────────────────────────────────────────────

@click.group()
@click.version_option("4.0.0", prog_name="buildly")
def cli():
    """Buildly CLI — understand, debug, deploy, monitor, and grow your app."""


# ─── init ────────────────────────────────────────────────────────────────────

@cli.command()
def init():
    """Initialize Buildly CLI inside an existing project."""
    if is_initialized():
        click.echo(click.style("✓ Already initialized (.buildly/ exists)", fg="yellow"))
    else:
        config_dir().mkdir(exist_ok=True)

    click.echo("Inspecting project...")
    ctx = collect_project_context()

    # Write .buildly/config.yaml
    cfg = load_config()
    cfg.setdefault("ai", {"provider": "noop"})
    cfg.setdefault("version", "4.0.0")
    save_config(cfg)

    # Write context files
    write_context_files(ctx)

    # Write deploy.yaml if missing
    if not Path("deploy.yaml").exists():
        save_deploy(_default_deploy_yaml(ctx))
        click.echo(click.style("✓ Created deploy.yaml", fg="green"))

    # Write .env.example hint if missing
    if not Path(".env.example").exists():
        Path(".env.example").write_text(
            "# Add required environment variables here\n# Example:\n# DATABASE_URL=\n"
        )
        click.echo(click.style("✓ Created .env.example", fg="green"))

    click.echo(click.style("✓ Created .buildly/config.yaml", fg="green"))
    click.echo(click.style("✓ Created .buildly/context.md", fg="green"))
    click.echo(click.style("✓ Created .buildly/deployment-check.md", fg="green"))
    click.echo()
    click.echo(f"  Detected: {ctx['framework']} / {ctx['language']}")
    click.echo()
    click.echo("Next steps:")
    click.echo("  buildly connect-ai --provider ollama --model qwen2.5-coder:7b")
    click.echo("  buildly inspect")
    click.echo("  buildly check")


# ─── connect-ai ──────────────────────────────────────────────────────────────

@cli.command("connect-ai")
@click.option("--provider", type=click.Choice(["ollama", "claude-code", "none"]),
              default="ollama", show_default=True)
@click.option("--model", default="qwen2.5-coder:7b", show_default=True,
              help="Model name for Ollama.")
@click.option("--host", default="http://localhost:11434", show_default=True,
              help="Ollama host URL (local or network).")
def connect_ai(provider, model, host):
    """Configure an AI provider (Ollama, Claude Code, or none)."""
    if not is_initialized():
        click.echo(click.style("Run 'buildly init' first.", fg="red"))
        sys.exit(1)

    cfg = load_config()

    if provider == "ollama":
        from .ai.ollama import OllamaProvider
        p = OllamaProvider(host=host, model=model)
        if p.is_available():
            click.echo(click.style(f"✓ Ollama reachable at {host}", fg="green"))
        else:
            click.echo(click.style(f"⚠ Ollama not reachable at {host}", fg="yellow"))
            click.echo("  Start Ollama with: ollama serve")
            click.echo(f"  Pull model with:   ollama pull {model}")
        cfg["ai"] = {"provider": "ollama", "model": model, "host": host}

    elif provider == "claude-code":
        from .ai.claude_code import ClaudeCodeProvider
        p = ClaudeCodeProvider()
        if p.is_available():
            click.echo(click.style("✓ Claude Code (claude) found in PATH", fg="green"))
        else:
            click.echo(click.style("⚠ Claude Code not found in PATH", fg="yellow"))
            click.echo("  Install from: https://claude.ai/code")
        cfg["ai"] = {"provider": "claude-code"}

    else:
        cfg["ai"] = {"provider": "noop"}
        click.echo("AI provider set to none. Deterministic mode only.")

    save_config(cfg)
    click.echo(click.style(f"✓ AI provider saved: {provider}", fg="green"))


# ─── inspect ─────────────────────────────────────────────────────────────────

@cli.command()
def inspect():
    """Inspect the current app and detect framework, language, config, and more."""
    ctx = collect_project_context()
    write_context_files(ctx)

    click.echo(click.style("Project Inspection", bold=True))
    click.echo(f"  Name:            {ctx['project_name']}")
    click.echo(f"  Framework:       {ctx['framework']}")
    click.echo(f"  Language:        {ctx['language']}")
    click.echo(f"  Package manager: {ctx['package_manager']}")
    click.echo(f"  Database:        {ctx['database']}")
    click.echo(f"  Port:            {ctx['port']}")
    click.echo(f"  Build command:   {ctx['build_command'] or '(none detected)'}")
    click.echo(f"  Dev command:     {ctx['dev_command'] or '(none detected)'}")
    git = ctx["git"]
    click.echo(f"  Branch:          {git.get('branch') or '(unknown)'}")
    click.echo(f"  Commit:          {git.get('commit') or '(unknown)'}")
    click.echo(f"  Repo:            {git.get('repo_url') or '(unknown)'}")
    click.echo()
    click.echo("  Infrastructure:")
    click.echo(f"    Dockerfile:    {'yes' if ctx['has_dockerfile'] else 'no'}")
    click.echo(f"    docker-compose:{'yes' if ctx['has_docker_compose'] else 'no'}")
    click.echo(f"    .env.example:  {'yes' if ctx['has_env_example'] else 'no'}")
    click.echo(f"    Tests:         {'yes' if ctx['has_tests'] else 'no'}")
    if ctx["env_vars"]:
        click.echo()
        click.echo("  Documented env vars:")
        for v in ctx["env_vars"]:
            click.echo(f"    - {v}")
    click.echo()
    click.echo("Context written to .buildly/context.md")


# ─── ask ─────────────────────────────────────────────────────────────────────

@cli.command()
@click.argument("question", nargs=-1, required=True)
def ask(question):
    """Ask the connected AI a question about your project."""
    q = " ".join(question)
    ctx = collect_project_context()
    provider = _load_ai_provider()

    cfg = load_config()
    ai_cfg = cfg.get("ai", {})
    provider_name = ai_cfg.get("provider", "noop")

    click.echo(click.style(f"Asking {provider_name}...", fg="cyan"))
    click.echo()
    answer = provider.answer_question(q, ctx)
    click.echo(answer)


# ─── check ───────────────────────────────────────────────────────────────────

@cli.command()
def check():
    """Run deterministic deployment readiness checks."""
    ctx = collect_project_context()
    checks = run_checks(ctx)

    click.echo(click.style("Deployment Readiness Check", bold=True))
    click.echo()

    has_fail = False
    has_warn = False
    for item in checks:
        _echo_check(item)
        if item["status"] == "fail":
            has_fail = True
        if item["status"] == "warn":
            has_warn = True

    click.echo()
    if has_fail:
        click.echo(click.style("Issues found. Run:", fg="red"))
        click.echo("  buildly fix-plan")
    elif has_warn:
        click.echo(click.style("Warnings found. Review before deploying.", fg="yellow"))
        click.echo("  buildly fix-plan    — get a remediation plan")
    else:
        click.echo(click.style("All checks passed. Ready to deploy.", fg="green"))
        click.echo("  buildly deploy --target local")


# ─── fix-plan ────────────────────────────────────────────────────────────────

@cli.command("fix-plan")
@click.option("--apply", is_flag=True, default=False,
              help="Apply AI-suggested fixes (use with caution).")
def fix_plan(apply):
    """Generate a step-by-step fix plan for deployment issues."""
    ctx = collect_project_context()
    checks = run_checks(ctx)
    errors = [c["message"] for c in checks if c["status"] in ("fail", "warn")]

    if not errors:
        click.echo(click.style("No issues found — nothing to fix!", fg="green"))
        return

    provider = _load_ai_provider()
    click.echo(click.style("Generating fix plan...", fg="cyan"))
    click.echo()
    plan = provider.generate_fix_plan(ctx, errors)
    click.echo(plan)

    if apply:
        click.echo()
        click.echo(click.style(
            "⚠ --apply is not yet fully implemented. Review the plan above and apply manually.",
            fg="yellow"
        ))
        _apply_basic_fixes(ctx)


def _apply_basic_fixes(ctx: dict) -> None:
    if not Path(".env.example").exists():
        Path(".env.example").write_text("# Add required environment variables here\n")
        click.echo(click.style("✓ Created .env.example", fg="green"))

    if not ctx["has_dockerfile"]:
        _generate_dockerfile(ctx)


def _generate_dockerfile(ctx: dict) -> None:
    framework = ctx["framework"]
    templates = {
        "vite": "templates/Dockerfile.vite",
        "nextjs": "templates/Dockerfile.next",
        "fastapi": "templates/Dockerfile.fastapi",
        "node": "templates/Dockerfile.node",
    }
    src = Path(__file__).parent.parent / templates.get(framework, "templates/Dockerfile.node")
    if src.exists():
        import shutil
        shutil.copy(src, "Dockerfile")
        click.echo(click.style("✓ Generated Dockerfile", fg="green"))
    else:
        click.echo(click.style("⚠ No Dockerfile template for this framework", fg="yellow"))


# ─── deploy ──────────────────────────────────────────────────────────────────

@cli.command()
@click.option("--target", type=click.Choice(["local", "gcp", "aws", "digitalocean"]),
              required=True)
def deploy(target):
    """Deploy the app to a target environment."""
    if not is_initialized():
        click.echo(click.style("Run 'buildly init' first.", fg="red"))
        sys.exit(1)

    deploy_cfg = load_deploy()
    ctx = collect_project_context()
    deploy_cfg["_git"] = ctx["git"]

    click.echo(click.style(f"Deploying to {target}...", bold=True))
    click.echo()

    # Run checks first
    checks = run_checks(ctx)
    fails = [c for c in checks if c["status"] == "fail"]
    if fails:
        click.echo(click.style("Deployment blocked — fix these issues first:", fg="red"))
        for f in fails:
            click.echo(f"  ✗ {f['message']}")
        click.echo()
        click.echo("Run: buildly fix-plan")
        sys.exit(1)

    provider = _get_deploy_provider(target)
    success = provider.deploy(deploy_cfg)

    if success:
        click.echo()
        click.echo(click.style(f"✓ Deployed to {target}", fg="green"))
        _update_deploy_config_after_deploy(target, deploy_cfg)
    else:
        click.echo(click.style(f"✗ Deployment to {target} failed", fg="red"))
        sys.exit(1)


def _get_deploy_provider(target: str):
    if target == "local":
        from .providers.local import LocalProvider
        return LocalProvider()
    elif target == "gcp":
        from .providers.gcp import GCPProvider
        return GCPProvider()
    elif target == "aws":
        from .providers.aws import AWSProvider
        return AWSProvider()
    elif target == "digitalocean":
        from .providers.digitalocean import DigitalOceanProvider
        return DigitalOceanProvider()


def _update_deploy_config_after_deploy(target: str, deploy_cfg: dict) -> None:
    cfg = load_config()
    cfg["last_deploy"] = {"target": target}
    save_config(cfg)


# ─── monitor ─────────────────────────────────────────────────────────────────

@cli.command()
@click.option("--url", default=None, help="Override URL to monitor.")
def monitor(url):
    """Check deployed app health."""
    deploy_cfg = load_deploy()
    monitoring = deploy_cfg.get("monitoring", {})
    health_path = monitoring.get("health_path", "/")
    expected_status = monitoring.get("expected_status", 200)

    cfg = load_config()
    last_deploy = cfg.get("last_deploy", {})

    if not url:
        target = last_deploy.get("target", "")
        if target == "local":
            port = deploy_cfg.get("app", {}).get("port", 8080)
            url = f"http://localhost:{port}{health_path}"
        else:
            click.echo(click.style(
                "No URL configured. Use --url to specify the deployed URL.",
                fg="yellow"
            ))
            click.echo("  Example: buildly monitor --url https://my-app.run.app")
            return

    click.echo(click.style(f"Checking {url}...", fg="cyan"))
    result = check_url(url, expected_status)

    if result["ok"]:
        click.echo(click.style(
            f"✓ Healthy — HTTP {result['status']} in {result['response_time_ms']}ms",
            fg="green"
        ))
    elif result["error"]:
        click.echo(click.style(f"✗ {result['error']}", fg="red"))
    else:
        click.echo(click.style(
            f"✗ Unexpected status {result['status']} (expected {expected_status})",
            fg="red"
        ))


# ─── labs group ──────────────────────────────────────────────────────────────

@cli.group()
def labs():
    """Commands for Buildly Labs integration."""


@labs.command("link")
@click.option("--project-id", required=True, help="Buildly Labs project ID.")
@click.option("--api-key", default=None,
              help="Buildly Labs API key (store in BUILDLY_LABS_API_KEY env var instead).")
def labs_link(project_id, api_key):
    """Link this project to a Buildly Labs project."""
    if not is_initialized():
        click.echo(click.style("Run 'buildly init' first.", fg="red"))
        sys.exit(1)

    cfg = load_config()
    cfg["labs"] = {"project_id": project_id}
    if api_key:
        click.echo(click.style(
            "⚠ Storing API key in config. Set BUILDLY_LABS_API_KEY env var instead for safety.",
            fg="yellow"
        ))
        cfg["labs"]["api_key"] = api_key
    save_config(cfg)

    click.echo(click.style(f"✓ Linked to Labs project: {project_id}", fg="green"))
    click.echo("  Run 'buildly labs sync' to push project intelligence.")


@labs.command("sync")
def labs_sync():
    """Push project and deployment intelligence to Buildly Labs."""
    if not is_initialized():
        click.echo(click.style("Run 'buildly init' first.", fg="red"))
        sys.exit(1)

    ctx = collect_project_context()
    cfg = load_config()
    deploy_cfg = load_deploy()
    labs_cfg = cfg.get("labs", {})
    project_id = labs_cfg.get("project_id", "")
    api_key = labs_cfg.get("api_key", "")

    git = ctx["git"]
    last_deploy = cfg.get("last_deploy", {})
    target = last_deploy.get("target", "")

    from .labs.models import SyncPayload, DeploymentInfo, LabsRef
    from .labs.client import LabsClient

    payload = SyncPayload(
        project_name=ctx["project_name"],
        repo_url=git.get("repo_url", ""),
        branch=git.get("branch", ""),
        commit=git.get("commit", ""),
        framework=ctx["framework"],
        deployment=DeploymentInfo(
            target=target,
            provider=_get_provider_name(deploy_cfg, target),
            url="",
            status="unknown",
        ),
        buildly_labs=LabsRef(
            project_id=project_id,
            environment=deploy_cfg.get("buildly", {}).get("environment", "dev"),
        ),
    )

    # Enrich with AI recommendations if available
    ai_provider = _load_ai_provider()
    labs_data = ai_provider.labs_summary(ctx)
    if "raw" in labs_data:
        payload.recommendations.marketplace_fit = labs_data["raw"]

    click.echo(click.style("Sync payload:", bold=True))
    click.echo(json.dumps(payload.to_dict(), indent=2))
    click.echo()

    if not project_id:
        click.echo(click.style(
            "⚠ No Labs project linked. Run 'buildly labs link --project-id <id>'",
            fg="yellow"
        ))
        click.echo("  Payload printed above for reference.")
        return

    client = LabsClient(api_key=api_key)
    if client.is_configured():
        ok = client.sync_deployment(payload)
        if ok:
            click.echo(click.style("✓ Synced to Buildly Labs", fg="green"))
        else:
            click.echo(click.style("✗ Sync failed — check your API key and network", fg="red"))
    else:
        click.echo(click.style(
            "⚠ BUILDLY_LABS_API_KEY not set. Payload printed above.",
            fg="yellow"
        ))


def _get_provider_name(deploy_cfg: dict, target: str) -> str:
    return (
        deploy_cfg.get("deploy", {})
        .get("targets", {})
        .get(target, {})
        .get("provider", target)
    )


# ─── legacy group ────────────────────────────────────────────────────────────

@cli.group()
def legacy():
    """Legacy app generation commands (Django, FastAPI microservices)."""


@legacy.command("django")
def legacy_django():
    """Run the legacy Django microservice generator (init.sh / django.sh)."""
    import shutil
    import subprocess
    script = Path(__file__).parent.parent / "django.sh"
    if not script.exists():
        click.echo(click.style("django.sh not found in CLI root.", fg="red"))
        sys.exit(1)
    click.echo(click.style("Running legacy Django generator...", fg="cyan"))
    subprocess.run(["bash", str(script)])


@legacy.command("fastapi")
def legacy_fastapi():
    """Run the legacy FastAPI microservice generator (fastapi.sh)."""
    import subprocess
    script = Path(__file__).parent.parent / "fastapi.sh"
    if not script.exists():
        click.echo(click.style("fastapi.sh not found in CLI root.", fg="red"))
        sys.exit(1)
    click.echo(click.style("Running legacy FastAPI generator...", fg="cyan"))
    subprocess.run(["bash", str(script)])


if __name__ == "__main__":
    cli()
