"""GCP Cloud Run deployment provider."""
import shutil
import subprocess
from .base import DeployProvider


class GCPProvider(DeployProvider):
    def deploy(self, config: dict) -> bool:
        if not shutil.which("gcloud"):
            print("  [error] gcloud not found. Install Google Cloud SDK first.")
            print("  https://cloud.google.com/sdk/docs/install")
            return False

        app = config.get("app", {})
        name = app.get("name", "buildly-app")
        deploy_cfg = config.get("deploy", {}).get("targets", {}).get("gcp", {})
        region = deploy_cfg.get("region", "us-central1")

        print(f"  Deploying {name} to GCP Cloud Run ({region})...")
        result = subprocess.run([
            "gcloud", "run", "deploy", name,
            "--source", ".",
            "--region", region,
            "--platform", "managed",
            "--allow-unauthenticated",
        ])
        return result.returncode == 0

    def status(self, config: dict) -> dict:
        app = config.get("app", {})
        name = app.get("name", "buildly-app")
        deploy_cfg = config.get("deploy", {}).get("targets", {}).get("gcp", {})
        region = deploy_cfg.get("region", "us-central1")

        if not shutil.which("gcloud"):
            return {"error": "gcloud not installed"}

        result = subprocess.run(
            ["gcloud", "run", "services", "describe", name,
             "--region", region, "--format", "value(status.url)"],
            capture_output=True,
            text=True,
        )
        url = result.stdout.strip() if result.returncode == 0 else ""
        return {"service": name, "url": url, "region": region}
