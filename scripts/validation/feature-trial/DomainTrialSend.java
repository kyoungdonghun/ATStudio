/** The domain trial worker accepts the exact domain prefix and the confirmed inbox only. */
public final class DomainTrialSend {
    public static void main(String[] args) {
        System.exit(SensTrialSubmit.run(args, "https://atmusic.co.kr/_mail-trial/",
                SensTrialSubmit.routingPin("recipient")));
    }
}
