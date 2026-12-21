def allow(total, paid, amount, seen, current):
    return ((seen == current) and ((amount > 0) and ((paid <= total) and (amount <= (total - paid)))))
