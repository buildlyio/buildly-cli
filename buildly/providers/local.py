"""Local Docker deployment provider."""
import shutil
import subprocess
from pathlib import Path
from .base import DeployProvider


class LocalProvider(DeployProvider):
    def deploy(self, config: dict) -> bool:
        app = config.get("app", {})
        name = app.get("name", "buildly-app")
        port = app.get("port", 8080)

        if not shutil.which("docker"):
            print("  [error] Docker not found. Install Docker Desktop first.")
            return False

        if not Path("Dockerfile").exists():
            print("  [error] Dockerfile not found. Run 'buildly fix-plan' to generate one.")
            return False

        print(f"  Building Docker image: {name}...")
        build = subprocess.run(["docker", "build", "-t", name, "."])
        if build.returncode != 0:
            print("  [error] Docker build failed.")
            return False

        # Stop existing container if running
        subprocess.run(
            ["docker", "rm", "-f", name],
            capture_output=True,
        )

        print(f"  Starting container on port {port}...")
        run = subprocess.run([
            "docker", "run", "-d",
            "--name", name,
            "-p", f"{port}:{port}",
            name,
        ])
        if run.returncode != 0:
            print("  [error] Docker run failed.")
            return False

        print(f"  App running at http://localhost:{port}")
        return True

    def status(self, config: dict) -> dict:
        app = config.get("app", {})
        name = app.get("name", "buildly-app")
        result = subprocess.run(
            ["docker", "inspect", "--format", "{{.State.Status}}", name],
            capture_output=True,
            text=True,
        )
        state = result.stdout.strip() if result.returncode == 0 else "not found"
        return {"container": name, "state": state}
