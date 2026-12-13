import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.security.KeyFactory;
import java.security.SecureRandom;
import java.security.Signature;
import java.security.spec.PKCS8EncodedKeySpec;
import java.security.spec.X509EncodedKeySpec;
import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;

/** Private stdin/stdout only. No secrets in argv or credentials in the application. */
public final class HistoryCrypto {
    static byte[] take(DataInputStream in, int size) throws Exception {
        byte[] bytes = new byte[size];
        in.readFully(bytes);
        return bytes;
    }

    public static void main(String[] args) throws Exception {
        var in = new DataInputStream(System.in);
        var out = new DataOutputStream(System.out);
        if (args[0].equals("sign")) {
            // Independent authority only. The VPS and the recovery client never possess this key.
            var signer = Signature.getInstance("Ed25519");
            signer.initSign(KeyFactory.getInstance("Ed25519").generatePrivate(
                    new PKCS8EncodedKeySpec(take(in, 48))));
            signer.update(take(in, 32));
            if (in.read() != -1) throw new IllegalArgumentException();
            out.write(signer.sign());
        } else if (args[0].equals("verify")) {
            var signature = Signature.getInstance("Ed25519");
            signature.initVerify(KeyFactory.getInstance("Ed25519")
                    .generatePublic(new X509EncodedKeySpec(take(in, 44))));
            byte[] signed = take(in, 64);
            signature.update(take(in, 32));
            if (in.read() != -1 || !signature.verify(signed)) throw new IllegalArgumentException();
            out.writeByte(1);
        } else {
            boolean seal = switch (args[0]) {
                case "seal" -> true;
                case "open" -> false;
                default -> throw new IllegalArgumentException();
            };
            var key = new SecretKeySpec(take(in, 32), "AES");
            var random = new SecureRandom();
            int count = in.readInt();
            if (count < 1 || count > 4096) throw new IllegalArgumentException();
            for (int index = 0; index < count; index++) {
                byte[] aad = take(in, 32);
                // Fixed-size envelopes also hide whether an individual event is CLOSE.
                byte[] nonce = seal ? new byte[12] : take(in, 12);
                if (seal) random.nextBytes(nonce);
                var cipher = Cipher.getInstance("AES/GCM/NoPadding");
                cipher.init(seal ? Cipher.ENCRYPT_MODE : Cipher.DECRYPT_MODE,
                        key, new GCMParameterSpec(128, nonce));
                cipher.updateAAD(aad);
                if (seal) out.write(nonce);
                out.write(cipher.doFinal(take(in, seal ? 144 : 160)));
            }
            if (in.read() != -1) throw new IllegalArgumentException();
        }
        out.flush();
    }
}
