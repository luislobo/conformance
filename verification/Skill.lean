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

def detail (declared present typed matched : Bool) : String :=
  if !declared || (present && typed && matched) then "validated" else "reject"

theorem detail_iff (d p t m : Bool) :
    detail d p t m = "validated" ↔
      d = false ∨ (p = true ∧ t = true ∧ m = true) := by
  cases d <;> cases p <;> cases t <;> cases m <;> decide

#print axioms detail_iff

def policy (strict declared contractOK savedOK requestedOK : Bool) : String :=
  if (!strict || declared) && contractOK && savedOK && requestedOK then "validated" else "reject"

theorem policy_iff (s d c r q : Bool) :
    policy s d c r q = "validated" ↔
      (s = false ∨ d = true) ∧ c = true ∧ r = true ∧ q = true := by
  cases s <;> cases d <;> cases c <;> cases r <;> cases q <;> decide

#print axioms policy_iff

def main (args : List String) : IO Unit := do
  for arg in args do
    match arg.toList with
    | [a, b, c] => IO.println (assess (a == '1') (b == '1') (c == '1'))
    | [r, s, c, f] => IO.println (evidence (r == '1') (s == '1') (c == '1') (f == '1'))
    | ['d', d, p, t, m] => IO.println (detail (d == '1') (p == '1') (t == '1') (m == '1'))
    | ['p', s, d, c, r, q] =>
      IO.println (policy (s == '1') (d == '1') (c == '1') (r == '1') (q == '1'))
    | _ => throw (IO.userError "expected eligibility, evidence, detail or policy flags")
