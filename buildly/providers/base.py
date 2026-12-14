"""Abstract deployment provider."""
from abc import ABC, abstractmethod


class DeployProvider(ABC):
    @abstractmethod
    def deploy(self, config: dict) -> bool:
        pass

    @abstractmethod
    def status(self, config: dict) -> dict:
        pass
