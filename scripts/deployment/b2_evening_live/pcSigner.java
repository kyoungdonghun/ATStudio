import java.security.*;
import java.security.spec.PKCS8EncodedKeySpec;
import java.security.spec.X509EncodedKeySpec;
import java.util.Arrays;

/** Private pipe only. This pair has no recovery authority. */
final class TicketSigner {
    public static void main(String[] args) throws Exception {
        byte[] frame = System.in.readNBytes(2049);
        if (args.length == 1 && args[0].equals("generate") && frame.length == 0) {
            KeyPair pair = KeyPairGenerator.getInstance("Ed25519").generateKeyPair();
            System.out.write(pair.getPublic().getEncoded());
            System.out.write(pair.getPrivate().getEncoded());
        } else if (args.length == 1 && args[0].equals("ticket") && frame.length > 92 && frame.length <= 2048) {
            KeyFactory kf = KeyFactory.getInstance("Ed25519");
            Signature instance = Signature.getInstance("Ed25519");
            instance.initSign(kf.generatePrivate(new PKCS8EncodedKeySpec(Arrays.copyOfRange(frame,44,92))));
            instance.update(frame,92,frame.length-92);
            byte[] signed = instance.sign();
            instance.initVerify(kf.generatePublic(new X509EncodedKeySpec(Arrays.copyOfRange(frame,0,44))));
            instance.update(frame,92,frame.length-92);
            if (!instance.verify(signed)) throw new IllegalArgumentException();
            System.out.write(signed);
        } else throw new IllegalArgumentException();
        System.out.flush();
    }
}
