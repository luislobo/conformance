------------------------------ MODULE Replay ------------------------------
\* Trace validation adapted to a fixed scenario. See REFERENCES.md.
EXTENDS StaleDeparture, Sequences
CONSTANT Events
VARIABLE row
allVars == <<vars, row>>

Start == Init /\ row = 1

Dispatch(event, id) ==
    CASE event = "Enter" -> Enter /\ id = nextId
      [] event = "Leave" -> Leave /\ id = physical
      [] event = "Receive" -> ReceiveDeparture /\ id = departure
      [] event = "Close" -> Close
      [] event = "Advance" -> Advance
      [] event = "Blocked" -> ~(ENABLED Advance) /\ UNCHANGED vars
      [] OTHER -> FALSE

ReplayNext ==
    IF row = Len(Events) THEN UNCHANGED allVars
    ELSE /\ row' = row + 1
         /\ Dispatch(Events[row + 1][1], Events[row + 1][2])

Matches == /\ phase = Events[row][3]
           /\ recorded = Events[row][4]
           /\ physical = Events[row][5]

ReplaySpec == Start /\ [][ReplayNext]_allVars
=============================================================================
