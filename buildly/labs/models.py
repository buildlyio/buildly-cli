"""Data models for Buildly Labs sync payloads."""
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class DeploymentInfo:
    target: str = ""
    provider: str = ""
    url: str = ""
    status: str = ""


@dataclass
class LabsRef:
    project_id: str = ""
    environment: str = "dev"


@dataclass
class Recommendations:
    features: list = field(default_factory=list)
    issues: list = field(default_factory=list)
    risks: list = field(default_factory=list)
    marketplace_fit: str = ""


@dataclass
class SyncPayload:
    project_name: str = ""
    repo_url: str = ""
    branch: str = ""
    commit: str = ""
    framework: str = ""
    deployment: DeploymentInfo = field(default_factory=DeploymentInfo)
    buildly_labs: LabsRef = field(default_factory=LabsRef)
    recommendations: Recommendations = field(default_factory=Recommendations)

    def to_dict(self) -> dict:
        return {
            "project_name": self.project_name,
            "repo_url": self.repo_url,
            "branch": self.branch,
            "commit": self.commit,
            "framework": self.framework,
            "deployment": asdict(self.deployment),
            "buildly_labs": asdict(self.buildly_labs),
            "recommendations": asdict(self.recommendations),
        }
