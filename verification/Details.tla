----------------------------- MODULE Details -----------------------------
CONSTANT SkipType
VARIABLES declared, present, typed, matched, phase
Init == /\ declared \in BOOLEAN /\ present \in BOOLEAN
        /\ typed \in BOOLEAN /\ matched \in BOOLEAN /\ phase = "inspect"
Next == /\ UNCHANGED <<declared, present, typed, matched>>
        /\ phase' = IF ~declared \/ (present /\ (typed \/ SkipType) /\ matched)
                     THEN "accepted" ELSE "rejected"
DeclaredSound == (phase = "accepted" /\ declared) => (present /\ typed /\ matched)
LegacyOpen == ~declared => phase # "rejected"
Boundary == (present /\ typed /\ matched) => phase # "rejected"
===========================================================================
