"""AWS App Runner deployment provider."""
import shutil
import subprocess
from .base import DeployProvider


class AWSProvider(DeployProvider):
    def deploy(self, config: dict) -> bool:
        if not shutil.which("aws"):
            print("  [error] AWS CLI not found. Install it first.")
            print("  https://docs.aws.amazon.com/cli/latest/userguide/install-cliv2.html")
            return False

        app = config.get("app", {})
        name = app.get("name", "buildly-app")
        deploy_cfg = config.get("deploy", {}).get("targets", {}).get("aws", {})
        region = deploy_cfg.get("region", "us-east-1")

        print(f"  AWS App Runner deployment for {name} ({region})...")
        print("  Note: AWS App Runner requires a container image in ECR.")
        print("  Steps:")
        print("    1. Build and push image: docker build -t {name} . && aws ecr ...")
        print("    2. Create App Runner service via AWS console or CLI")
        print("    3. Run: buildly monitor --url <app-runner-url>")
        print("")
        print("  Full automation coming in a future release.")
        print("  See docs/aws-app-runner.md for the manual steps.")
        return True  # Informational for now

    def status(self, config: dict) -> dict:
        return {"note": "AWS App Runner status — run 'aws apprunner list-services'"}
