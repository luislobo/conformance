def assess (blocked dirty selected : Bool) : String :=
  if blocked then "blocked"
  else if dirty then "dirty"
  else if selected then "needs_evidence" else "no_selection"

theorem eligible_iff (blocked dirty selected : Bool) :
    assess blocked dirty selected = "needs_evidence" ↔
      blocked = false ∧ dirty = false ∧ selected = true := by
  cases blocked <;> cases dirty <;> cases selected <;> decide

#print axioms eligible_iff

def evidence (revision scope complete fresh : Bool) : String :=
  if revision && scope && complete && fresh then "validated" else "reject"

theorem evidence_iff (r s c f : Bool) :
    evidence r s c f = "validated" ↔
      r = true ∧ s = true ∧ c = true ∧ f = true := by
  cases r <;> cases s <;> cases c <;> cases f <;> decide

#print axioms evidence_iff

def main (args : List String) : IO Unit := do
  for arg in args do
    match arg.toList with
    | [a, b, c] => IO.println (assess (a == '1') (b == '1') (c == '1'))
    | [r, s, c, f] => IO.println (evidence (r == '1') (s == '1') (c == '1') (f == '1'))
    | _ => throw (IO.userError "expected three eligibility or four evidence flags")
