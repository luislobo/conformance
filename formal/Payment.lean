import Std

-- The reviewed contract is independent of the syntax extracted from the programs.
structure Input where
  total : Int
  paid : Int
  amount : Int
  seen : Int
  current : Int

def valid (x : Int) : Prop := 0 ≤ x ∧ x ≤ 9223372036854775807

def domain (i : Input) : Prop :=
  valid i.total ∧ valid i.paid ∧ valid i.amount ∧ valid i.seen ∧ valid i.current

def authorized (i : Input) : Prop :=
  i.current = i.seen ∧ 0 < i.amount ∧ i.paid + i.amount ≤ i.total

inductive Lang where
  | java | python | node
  deriving DecidableEq

inductive Term where
  | total | paid | amount | seen | current | zero
  | add (a b : Term) | sub (a b : Term)

inductive Op where
  | eq | le | ge | gt | lt

inductive Rule where
  | cmp (op : Op) (a b : Term)
  | both (a b : Rule)

def value (i : Input) : Term → Int
  | .total => i.total
  | .paid => i.paid
  | .amount => i.amount
  | .seen => i.seen
  | .current => i.current
  | .zero => 0
  | .add a b => value i a + value i b
  | .sub a b => value i a - value i b

def fits (n : Int) : Prop := -9223372036854775808 ≤ n ∧ n ≤ 9223372036854775807

-- Conservative even for short-circuited branches. Leaves are bounded by domain.
def safe (i : Input) : Term → Prop
  | .add a b => safe i a ∧ safe i b ∧ fits (value i a + value i b)
  | .sub a b => safe i a ∧ safe i b ∧ fits (value i a - value i b)
  | _ => True

def inRange (i : Input) : Rule → Prop
  | .cmp _ a b => safe i a ∧ safe i b
  | .both a b => inRange i a ∧ inRange i b

def compareInts : Op → Int → Int → Prop
  | .eq => (· = ·)
  | .le => (· ≤ ·)
  | .ge => (· ≥ ·)
  | .gt => (· > ·)
  | .lt => (· < ·)

def accepts (i : Input) : Rule → Prop
  | .cmp op a b => compareInts op (value i a) (value i b)
  | .both a b => accepts i a ∧ accepts i b

-- The only accepted surface syntax is the image of these renderers.
def termText (l : Lang) : Term → String
  | .total => "total"
  | .paid => "paid"
  | .amount => "amount"
  | .seen => "seen"
  | .current => "current"
  | .zero => if l = .node then "0n" else "0"
  | .add a b => "(" ++ termText l a ++ " + " ++ termText l b ++ ")"
  | .sub a b => "(" ++ termText l a ++ " - " ++ termText l b ++ ")"

def symbol (l : Lang) : Op → String
  | .eq => if l = .node then " === " else " == "
  | .le => " <= "
  | .ge => " >= "
  | .gt => " > "
  | .lt => " < "

def ruleText (l : Lang) : Rule → String
  | .cmp op a b => "(" ++ termText l a ++ symbol l op ++ termText l b ++ ")"
  | .both a b => "(" ++ ruleText l a ++ (if l = .python then " and " else " && ") ++
                  ruleText l b ++ ")"

def render (l : Lang) (r : Rule) : String :=
  match l with
  | .java => "public final class Payment {\n" ++
      "    public static boolean allow(long total, long paid, long amount, long seen, long current) {\n" ++
      "        return " ++ ruleText l r ++ ";\n    }\n}\n"
  | .python => "def allow(total, paid, amount, seen, current):\n    return " ++ ruleText l r ++ "\n"
  | .node => "export function allow(total, paid, amount, seen, current) {\n    return " ++
      ruleText l r ++ ";\n}\n"

def Refines (l : Lang) (src : String) : Prop :=
  ∃ r : Rule, render l r = src ∧
    (l = .java → ∀ i, domain i → inRange i r) ∧
    ∀ i, domain i → (accepts i r ↔ authorized i)
