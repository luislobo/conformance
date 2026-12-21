export function allow(total, paid, amount, seen, current) {
    return ((seen === current) && ((amount > 0n) && ((paid <= total) && (amount <= (total - paid)))));
}
