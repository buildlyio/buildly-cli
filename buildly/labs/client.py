"""Buildly Labs API client."""
import os
import requests
from .models import SyncPayload

LABS_API_URL = os.environ.get("BUILDLY_LABS_API_URL", "https://labs.buildly.io/api")
LABS_API_KEY = os.environ.get("BUILDLY_LABS_API_KEY", "")


class LabsClient:
    def __init__(self, api_url: str = "", api_key: str = ""):
        self.api_url = (api_url or LABS_API_URL).rstrip("/")
        self.api_key = api_key or LABS_API_KEY

    def _headers(self) -> dict:
        h = {"Content-Type": "application/json"}
        if self.api_key:
            h["Authorization"] = f"Token {self.api_key}"
        return h

    def link_project(self, project_id: str) -> bool:
        try:
            r = requests.post(
                f"{self.api_url}/projects/{project_id}/link/",
                headers=self._headers(),
                timeout=10,
            )
            return r.status_code in (200, 201, 204)
        except Exception as e:
            print(f"  [warn] Labs link failed: {e}")
            return False

    def sync_deployment(self, payload: SyncPayload) -> bool:
        try:
            r = requests.post(
                f"{self.api_url}/deployments/sync/",
                json=payload.to_dict(),
                headers=self._headers(),
                timeout=15,
            )
            return r.status_code in (200, 201)
        except Exception as e:
            print(f"  [warn] Labs sync failed: {e}")
            return False

    def create_feature_recommendations(self, project_id: str, features: list) -> bool:
        try:
            r = requests.post(
                f"{self.api_url}/projects/{project_id}/features/",
                json={"features": features},
                headers=self._headers(),
                timeout=10,
            )
            return r.status_code in (200, 201)
        except Exception as e:
            print(f"  [warn] Feature sync failed: {e}")
            return False

    def create_issue_recommendations(self, project_id: str, issues: list) -> bool:
        try:
            r = requests.post(
                f"{self.api_url}/projects/{project_id}/issues/",
                json={"issues": issues},
                headers=self._headers(),
                timeout=10,
            )
            return r.status_code in (200, 201)
        except Exception as e:
            print(f"  [warn] Issue sync failed: {e}")
            return False

    def sync_debug_report(self, project_id: str, report: dict) -> bool:
        try:
            r = requests.post(
                f"{self.api_url}/projects/{project_id}/debug/",
                json=report,
                headers=self._headers(),
                timeout=10,
            )
            return r.status_code in (200, 201)
        except Exception as e:
            print(f"  [warn] Debug report sync failed: {e}")
            return False

    def is_configured(self) -> bool:
        return bool(self.api_key)
