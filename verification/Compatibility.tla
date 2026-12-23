------------------------- MODULE Compatibility -------------------------
CONSTANT Swap
VARIABLES gate, known, matches, phase
Init == /\ gate \in BOOLEAN /\ known \in BOOLEAN /\ matches \in BOOLEAN /\ phase = "parse"
Next == /\ UNCHANGED <<gate, known, matches>>
        /\ phase' = IF ~known THEN "unknown" ELSE IF gate = Swap THEN "prove"
                    ELSE IF matches THEN "verify" ELSE "rejected"
Operation == phase # "parse" =>
             /\ (phase = "unknown") <=> ~known
             /\ (phase = "prove") <=> (known /\ ~gate)
             /\ (phase = "verify") <=> (known /\ gate /\ matches)
             /\ (phase = "rejected") <=> (known /\ gate /\ ~matches)
=========================================================================
