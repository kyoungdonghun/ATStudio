/** Offline method tests. No sockets, child processes or resolution. */
@SuppressWarnings("removal")
public final class GuardCheck {
    private static void denied(Runnable attempt) {
        try {
            attempt.run();
            throw new AssertionError();
        } catch (SecurityException expected) {
            // The same rejection is required for the original and the diagnostic guard.
        }
    }
    public static void main(String[] args) {
        SecurityManager guard = System.getSecurityManager();
        if (!guard.getClass().getName().equals("FixtureSockets")) throw new AssertionError();
        guard.checkConnect("127.0.0.1", 19306);
        guard.checkConnect("localhost", 19306);
        guard.checkAccept("127.0.0.1", 43210);
        guard.checkListen(19480);
        denied(() -> guard.checkConnect("127.0.0.1", 19480));
        denied(() -> guard.checkConnect("127.0.0.1", 19125));
        denied(() -> guard.checkConnect("192.0.2.1", 443));
        denied(() -> guard.checkConnect("example.invalid", -1));
        denied(() -> guard.checkAccept("192.0.2.2", 1));
        denied(() -> guard.checkListen(19306));
        denied(() -> guard.checkExec("none"));
        denied(() -> guard.checkMulticast(null));
        denied(() -> guard.checkPermission(new RuntimePermission("setSecurityManager")));
        System.out.println("GUARD_CHECK_PASS");
    }
}
