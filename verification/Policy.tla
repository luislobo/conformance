----------------------------- MODULE Policy -----------------------------
CONSTANT SkipSaved
VARIABLES strict, declared, contractOK, savedOK, requestedOK, phase
Init == /\ strict \in BOOLEAN /\ declared \in BOOLEAN /\ contractOK \in BOOLEAN
        /\ savedOK \in BOOLEAN /\ requestedOK \in BOOLEAN /\ phase = "inspect"
Next == /\ UNCHANGED <<strict, declared, contractOK, savedOK, requestedOK>>
        /\ phase' = IF (~strict \/ declared) /\ contractOK /\ (savedOK \/ SkipSaved) /\ requestedOK
                     THEN "accepted" ELSE "rejected"
AllRequired == phase = "accepted" => (contractOK /\ savedOK /\ requestedOK)
StrictDeclared == (strict /\ ~declared) => phase # "accepted"
PassingAllowed == (contractOK /\ savedOK /\ requestedOK /\ (declared \/ ~strict)) => phase # "rejected"
==========================================================================
