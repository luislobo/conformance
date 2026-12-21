public final class Payment {
    public static boolean allow(long total, long paid, long amount, long seen, long current) {
        return ((seen == current) && ((amount > 0) && ((paid <= total) && (amount <= (total - paid)))));
    }
}
