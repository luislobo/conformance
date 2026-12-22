def disposition (touched updated reason : Bool) : String :=
  if !touched then "unaffected"
  else if updated then "updated"
  else if reason then "reused" else "needs_reuse"

theorem reuse_iff (touched updated reason : Bool) :
    disposition touched updated reason = "reused" ↔
      touched = true ∧ updated = false ∧ reason = true := by
  cases touched <;> cases updated <;> cases reason <;> decide

#print axioms reuse_iff

def main (args : List String) : IO Unit := do
  for arg in args do
    match arg.toList with
    | [a, b, c] => IO.println (disposition (a == '1') (b == '1') (c == '1'))
    | _ => throw (IO.userError "expected three flags")
