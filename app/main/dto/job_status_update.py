from dataclasses import dataclass, asdict
from typing import Optional


@dataclass
class JobStatusUpdateDto:
    uuid: str
    status: int
    log: Optional[str] = None
    exit_code: Optional[int] = None

    def dict(self):
        return asdict(self)
