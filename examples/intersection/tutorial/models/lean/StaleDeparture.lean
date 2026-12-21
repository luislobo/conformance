namespace StaleDeparture

def receiveDeparture (occupant : Option Nat) (departure : Nat) : Option Nat :=
  if occupant = some departure then none else occupant

theorem stale_departure_preserves_occupant (current departure : Nat)
    (stale_departure : current ≠ departure) :
    receiveDeparture (some current) departure = some current := by
  simp [receiveDeparture, stale_departure]

theorem matching_departure_clears_occupant (current : Nat) :
    receiveDeparture (some current) current = none := by
  simp [receiveDeparture]

#print axioms stale_departure_preserves_occupant
#print axioms matching_departure_clears_occupant

end StaleDeparture
