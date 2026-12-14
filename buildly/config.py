import os
import yaml
from pathlib import Path

BUILDLY_DIR = ".buildly"
CONFIG_FILE = f"{BUILDLY_DIR}/config.yaml"
DEPLOY_FILE = "deploy.yaml"

LABS_API_URL = os.environ.get("BUILDLY_LABS_API_URL", "https://labs.buildly.io/api")
LABS_API_KEY = os.environ.get("BUILDLY_LABS_API_KEY", "")


def config_dir() -> Path:
    return Path(BUILDLY_DIR)


def config_path() -> Path:
    return Path(CONFIG_FILE)


def deploy_path() -> Path:
    return Path(DEPLOY_FILE)


def load_config() -> dict:
    path = config_path()
    if not path.exists():
        return {}
    with open(path) as f:
        return yaml.safe_load(f) or {}


def save_config(data: dict) -> None:
    path = config_path()
    path.parent.mkdir(exist_ok=True)
    with open(path, "w") as f:
        yaml.dump(data, f, default_flow_style=False)


def load_deploy() -> dict:
    path = deploy_path()
    if not path.exists():
        return {}
    with open(path) as f:
        return yaml.safe_load(f) or {}


def save_deploy(data: dict) -> None:
    with open(deploy_path(), "w") as f:
        yaml.dump(data, f, default_flow_style=False)


def is_initialized() -> bool:
    return config_path().exists()
