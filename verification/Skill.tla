----------------------------- MODULE Skill -----------------------------
CONSTANT AllowEmpty
VARIABLES blocked, dirty, selected, matching, complete, phase
Init == /\ blocked \in BOOLEAN /\ dirty \in BOOLEAN /\ selected \in BOOLEAN
        /\ matching \in BOOLEAN /\ complete \in BOOLEAN /\ phase = "inspect"
Next == /\ UNCHANGED <<blocked, dirty, selected, matching, complete>>
        /\ phase' = CASE phase = "inspect" ->
                         IF blocked THEN "blocked" ELSE IF dirty THEN "dirty"
                         ELSE IF selected \/ AllowEmpty THEN "needs_evidence" ELSE "no_selection"
                      [] phase = "needs_evidence" ->
                         IF matching /\ complete THEN "validated" ELSE "reject"
                      [] OTHER -> phase
Eligible == phase = "needs_evidence" => ~blocked /\ ~dirty /\ selected
Current == phase = "validated" => ~blocked /\ ~dirty /\ selected /\ matching /\ complete
=============================================================================
