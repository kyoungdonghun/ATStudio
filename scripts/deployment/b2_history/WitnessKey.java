import java.security.KeyPairGenerator;

/** Windows witness only. Capture the binary output directly into the DPAPI enrollment process. */
public final class WitnessKey {
    public static void main(String[] args) throws Exception {
        if (args.length != 0 || System.console() != null) throw new IllegalStateException();
        var pair = KeyPairGenerator.getInstance("Ed25519").generateKeyPair();
        System.out.write(pair.getPublic().getEncoded());
        System.out.write(pair.getPrivate().getEncoded());
        System.out.flush();
    }
}
