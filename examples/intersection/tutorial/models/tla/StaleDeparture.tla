--------------------------- MODULE StaleDeparture ---------------------------
EXTENDS Naturals

CONSTANT Fault
VARIABLES phase, physical, recorded, departure, nextId

vars == <<phase, physical, recorded, departure, nextId>>
Empty == 0
VehicleIds == 1..2

Init ==
    /\ phase = "EastGreen"
    /\ physical = Empty
    /\ recorded = Empty
    /\ departure = Empty
    /\ nextId = 1

Enter ==
    /\ phase = "EastGreen"
    /\ physical = Empty
    /\ recorded = Empty
    /\ nextId \in VehicleIds
    /\ physical' = nextId
    /\ recorded' = nextId
    /\ nextId' = nextId + 1
    /\ UNCHANGED <<phase, departure>>

Leave ==
    /\ physical # Empty
    /\ departure' = physical
    /\ physical' = Empty
    /\ UNCHANGED <<phase, recorded, nextId>>

Close ==
    /\ phase = "EastGreen"
    /\ phase' = "AllRed"
    /\ UNCHANGED <<physical, recorded, departure, nextId>>

ReceiveDeparture ==
    /\ departure # Empty
    /\ recorded' = IF departure = recorded \/ Fault = "movementOnly"
                   THEN Empty ELSE recorded
    /\ UNCHANGED <<phase, physical, departure, nextId>>

Advance ==
    /\ phase = "AllRed"
    /\ recorded = Empty
    /\ phase' = "ConflictingGreen"
    /\ UNCHANGED <<physical, recorded, departure, nextId>>

Finished ==
    /\ phase = "ConflictingGreen"
    /\ UNCHANGED vars

Next == Enter \/ Leave \/ Close \/ ReceiveDeparture \/ Advance \/ Finished
Spec == Init /\ [][Next]_vars

NoConflictingGreenWithOccupant ==
    phase = "ConflictingGreen" => physical = Empty
=============================================================================
