public final class Probe {
    public static void main(String[] args) {
        for (int i = 0; i < args.length; i += 5) {
            System.out.println(Payment.allow(Long.parseLong(args[i]), Long.parseLong(args[i + 1]),
                Long.parseLong(args[i + 2]), Long.parseLong(args[i + 3]), Long.parseLong(args[i + 4])));
        }
    }
}
