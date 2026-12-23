----------------------------- MODULE Skill -----------------------------
CONSTANTS AllowEmpty, SkipScope
VARIABLES blocked, dirty, selected, revision, scope, complete, fresh, phase
Init == /\ blocked \in BOOLEAN /\ dirty \in BOOLEAN /\ selected \in BOOLEAN
        /\ revision \in BOOLEAN /\ scope \in BOOLEAN
        /\ complete \in BOOLEAN /\ fresh \in BOOLEAN /\ phase = "inspect"
Next == /\ UNCHANGED <<blocked, dirty, selected, revision, scope, complete, fresh>>
        /\ phase' = CASE phase = "inspect" ->
                         IF blocked THEN "blocked" ELSE IF dirty THEN "dirty"
                         ELSE IF selected \/ AllowEmpty THEN "needs_evidence" ELSE "no_selection"
                      [] phase = "needs_evidence" ->
                         IF revision /\ (scope \/ SkipScope) /\ complete /\ fresh
                         THEN "validated" ELSE "reject"
                      [] OTHER -> phase
Eligible == phase = "needs_evidence" => ~blocked /\ ~dirty /\ selected
Current == phase = "validated" => ~blocked /\ ~dirty /\ selected /\ revision /\ scope /\ complete /\ fresh
ValidAccepted == phase = "reject" => ~(revision /\ scope /\ complete /\ fresh)
=============================================================================
