"""A simulated controller for the capstone's eastbound handoff."""

from dataclasses import dataclass
from enum import Enum


class Phase(Enum):
    EAST_GREEN = "EastGreen"
    ALL_RED = "AllRed"
    CONFLICTING_GREEN = "ConflictingGreen"


@dataclass
class Controller:
    phase: Phase = Phase.EAST_GREEN
    eastbound_occupant: int | None = None

    def enter_eastbound(self, vehicle_id: int) -> bool:
        if self.phase is not Phase.EAST_GREEN or self.eastbound_occupant is not None:
            return False
        self.eastbound_occupant = vehicle_id
        return True

    def receive_eastbound_departure(self, vehicle_id: int) -> None:
        if self.eastbound_occupant == vehicle_id:
            self.eastbound_occupant = None

    def close(self) -> None:
        if self.phase is Phase.EAST_GREEN:
            self.phase = Phase.ALL_RED

    def advance(self) -> bool:
        if self.phase is not Phase.ALL_RED or self.eastbound_occupant is not None:
            return False
        self.phase = Phase.CONFLICTING_GREEN
        return True
