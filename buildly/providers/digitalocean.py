"""DigitalOcean App Platform deployment provider."""
import shutil
import subprocess
from .base import DeployProvider


class DigitalOceanProvider(DeployProvider):
    def deploy(self, config: dict) -> bool:
        if not shutil.which("doctl"):
            print("  [error] doctl not found. Install it first.")
            print("  https://docs.digitalocean.com/reference/doctl/how-to/install/")
            return False

        app = config.get("app", {})
        name = app.get("name", "buildly-app")
        deploy_cfg = config.get("deploy", {}).get("targets", {}).get("digitalocean", {})
        region = deploy_cfg.get("region", "nyc1")

        print(f"  DigitalOcean App Platform deployment for {name} ({region})...")
        # doctl apps create requires an app spec yaml
        spec_path = ".buildly/do-app-spec.yaml"
        self._write_app_spec(spec_path, name, region, config)
        result = subprocess.run(["doctl", "apps", "create", "--spec", spec_path])
        return result.returncode == 0

    def _write_app_spec(self, path: str, name: str, region: str, config: dict) -> None:
        import yaml
        from pathlib import Path
        git = config.get("_git", {})
        spec = {
            "name": name,
            "region": region,
            "services": [{
                "name": name,
                "github": {
                    "repo": git.get("repo_url", ""),
                    "branch": git.get("branch", "main"),
                    "deploy_on_push": True,
                },
                "build_command": config.get("build", {}).get("command", ""),
                "run_command": config.get("run", {}).get("command", ""),
                "http_port": config.get("app", {}).get("port", 8080),
            }],
        }
        Path(path).parent.mkdir(exist_ok=True)
        with open(path, "w") as f:
            yaml.dump(spec, f)

    def status(self, config: dict) -> dict:
        if not shutil.which("doctl"):
            return {"error": "doctl not installed"}
        result = subprocess.run(
            ["doctl", "apps", "list", "--format", "ID,Spec.Name,ActiveDeployment.Phase"],
            capture_output=True,
            text=True,
        )
        return {"output": result.stdout.strip()}
