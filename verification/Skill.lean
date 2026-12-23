def assess (blocked dirty selected : Bool) : String :=
  if blocked then "blocked"
  else if dirty then "dirty"
  else if selected then "needs_evidence" else "no_selection"

theorem eligible_iff (blocked dirty selected : Bool) :
    assess blocked dirty selected = "needs_evidence" ↔
      blocked = false ∧ dirty = false ∧ selected = true := by
  cases blocked <;> cases dirty <;> cases selected <;> decide

#print axioms eligible_iff

def main (args : List String) : IO Unit := do
  for arg in args do
    match arg.toList with
    | [a, b, c] => IO.println (assess (a == '1') (b == '1') (c == '1'))
    | _ => throw (IO.userError "expected three flags")
