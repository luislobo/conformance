----------------------------- MODULE Mode -----------------------------
CONSTANT AllowConflict
VARIABLES strict, verify, phase
Init == /\ strict \in BOOLEAN /\ verify \in BOOLEAN /\ phase = "parse"
Next == /\ UNCHANGED <<strict, verify>>
        /\ phase' = IF strict /\ verify /\ ~AllowConflict THEN "reject"
                    ELSE IF verify THEN "execute" ELSE "inspect"
StrictReadOnly == strict => phase # "execute"
Dispatch == phase # "parse" =>
            /\ (phase = "reject") <=> (strict /\ verify)
            /\ (phase = "execute") <=> (verify /\ ~strict)
=============================================================================
