"""Record a controlled two-vehicle scenario as a TLC input module."""

import argparse
import json

from .stale_departure import Controller


class MovementOnly(Controller):
    """Deliberate fault. Any departure clears the current slot."""

    def receive_eastbound_departure(self, vehicle_id):
        self.eastbound_occupant = None


def capture(controller):
    rows = []
    physical = 0

    def observe(event, vehicle=0):
        rows.append((event, vehicle, controller.phase.value,
                     controller.eastbound_occupant or 0, physical))

    observe("Init")
    for vehicle in (1, 2):
        if not controller.enter_eastbound(vehicle):
            raise RuntimeError(f"Unexpected refusal for vehicle {vehicle}")
        physical = vehicle
        observe("Enter", vehicle)
        if vehicle == 2:
            controller.close()
            observe("Close")
            controller.receive_eastbound_departure(1)
            observe("Receive", 1)
            if controller.advance():
                observe("Advance")
                return rows
            observe("Blocked")
        physical = 0
        observe("Leave", vehicle)
        controller.receive_eastbound_departure(vehicle)
        observe("Receive", vehicle)
    observe("Advance" if controller.advance() else "Blocked")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--movement-only", action="store_true")
    fault = parser.parse_args().movement_only
    rows = capture(MovementOnly() if fault else Controller())
    name = "Faulty" if fault else "Valid"
    print(f"---------------- MODULE {name} ----------------")
    print("EXTENDS Replay")
    print("Rows == <<")
    print(",\n".join("  <<" + ", ".join(map(json.dumps, row)) + ">>" for row in rows))
    print(">>")
    print("==================================================")


if __name__ == "__main__":
    main()
