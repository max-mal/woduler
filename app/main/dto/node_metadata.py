from dataclasses import dataclass, asdict
from typing import Dict, List, Any


@dataclass
class NodeMetadataDto:
    tags: List[str]
    annotations: Dict[str, Any]

    def dict(self):
        return asdict(self)
