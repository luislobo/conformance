--------------------------- MODULE Reuse ---------------------------
CONSTANT SkipReason
VARIABLES touched, updated, reason, phase
vars == <<touched, updated, reason, phase>>
Init == /\ touched \in BOOLEAN /\ updated \in BOOLEAN /\ reason \in BOOLEAN
        /\ phase = "inspect"
Next == /\ UNCHANGED <<touched, updated, reason>>
        /\ phase' = CASE phase = "inspect" ->
                          IF ~touched THEN "unaffected"
                          ELSE IF updated THEN "updated"
                          ELSE IF reason \/ SkipReason THEN "reused" ELSE "needs_reuse"
                       [] OTHER -> phase
Safe == phase = "reused" => touched /\ ~updated /\ reason
Complete == phase = "needs_reuse" => touched /\ ~updated /\ ~reason
=============================================================================
