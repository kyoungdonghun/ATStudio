import com.atstudio.atstudio.service.mail.AuthenticatedBillingRelay;
import com.atstudio.atstudio.service.mail.OperationalMailSender;
import org.springframework.mail.javamail.JavaMailSenderImpl;
import java.io.DataInputStream;
import java.io.OutputStream;
import java.io.PrintStream;

public final class OperationalSmtpFixture {
    public static void main(String[] args) {
        System.setOut(new PrintStream(OutputStream.nullOutputStream()));
        System.setErr(new PrintStream(OutputStream.nullOutputStream()));
        try (var in = new DataInputStream(System.in)) {
            String password = SensTrialSubmit.field(in), to = SensTrialSubmit.field(in), subject = SensTrialSubmit.field(in),
                    html = SensTrialSubmit.field(in), key = SensTrialSubmit.field(in);
            if (in.read() != -1) throw new IllegalArgumentException();
            var mail = new JavaMailSenderImpl();
            mail.setHost("127.0.0.1"); mail.setPort(19125); mail.setUsername("atstudio-app"); mail.setPassword(password);
            var properties = mail.getJavaMailProperties();
            properties.setProperty("mail.smtp.auth", "true");
            for (String name : new String[]{"timeout","connectiontimeout","writetimeout"}) properties.setProperty("mail.smtp." + name, "40000");
            new OperationalMailSender(mail, new AuthenticatedBillingRelay(mail)).send(to, key, subject, html);
        } catch (Exception failure) {
            System.exit(1);
        }
    }
}
