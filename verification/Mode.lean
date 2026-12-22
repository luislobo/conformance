def mode (strict verify : Bool) : String :=
  if strict && verify then "reject"
  else if verify then "execute" else "inspect"

theorem strict_mode (verify : Bool) :
    mode true verify = (if verify then "reject" else "inspect") := by
  cases verify <;> decide

#print axioms strict_mode
