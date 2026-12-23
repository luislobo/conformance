def dispatch (gate known consistent : Bool) : String :=
  if !known then "unknown"
  else if !gate then "prove"
  else if consistent then "verify" else "rejected"

theorem dispatch_iff (gate known consistent : Bool) :
    (dispatch gate known consistent = "unknown" ↔ known = false) ∧
    (dispatch gate known consistent = "prove" ↔ known = true ∧ gate = false) ∧
    (dispatch gate known consistent = "verify" ↔ known = true ∧ gate = true ∧ consistent = true) ∧
    (dispatch gate known consistent = "rejected" ↔ known = true ∧ gate = true ∧ consistent = false) := by
  cases gate <;> cases known <;> cases consistent <;> decide

#print axioms dispatch_iff

def main (args : List String) : IO Unit := do
  for arg in args do
    match arg.toList with
    | [g, k, m] => IO.println (dispatch (g == '1') (k == '1') (m == '1'))
    | _ => throw (IO.userError "expected three dispatch flags")
