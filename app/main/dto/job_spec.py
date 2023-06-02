from dataclasses import dataclass, asdict, field
from typing import Optional, List, Dict


@dataclass
class JobSpecDto:
    TYPE_NODE = 'node'
    TYPE_CONTAINER = 'container'

    type: str
    requirements: Dict
    command: str
    args: List[str]

    env: Dict = field(default_factory=lambda: {})
    files: Dict = field(default_factory=lambda: {})
    requests: Dict = field(default_factory=lambda: {})

    image: Optional[str] = None
    workdir: Optional[str] = None

    def dict(self):
        return asdict(self)
