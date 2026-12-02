package com.atstudio.atstudio.service.mail;

import jakarta.mail.Message;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.mail.MailException;
import org.springframework.mail.javamail.JavaMailSenderImpl;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.PrintWriter;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class AuthenticatedBillingRelayTest {
    private JavaMailSenderImpl configuredSender(int port) {
        var sender = new JavaMailSenderImpl();
        sender.setHost("127.0.0.1");
        sender.setPort(port);
        sender.setUsername("atstudio-app");
        sender.setPassword("synthetic-only");
        sender.getJavaMailProperties().setProperty("mail.smtp.auth", "true");
        sender.getJavaMailProperties().setProperty("mail.smtp.timeout", "3000");
        return sender;
    }

    @Test
    void productionSenderRejectsCapturePortMissingCredentialsAndDisabledAuth() {
        var sender = configuredSender(1025);
        assertThatThrownBy(() -> new AuthenticatedBillingRelay(sender)).isInstanceOf(IllegalArgumentException.class);
        sender.setPort(19125);
        sender.setPassword(" ");
        assertThatThrownBy(() -> new AuthenticatedBillingRelay(sender)).isInstanceOf(IllegalArgumentException.class);
        sender.setPassword("synthetic-only");
        sender.getSession().getProperties().setProperty("mail.smtp.auth", "false");
        assertThatThrownBy(() -> new AuthenticatedBillingRelay(sender)).isInstanceOf(IllegalArgumentException.class);
    }

    @ParameterizedTest
    @ValueSource(booleans = {true, false})
    void messageRequiresAuthenticationOnItsOwnConnection(boolean advertisesAuth) throws Exception {
        try (var socket = new ServerSocket(0, 1, InetAddress.getByName("127.0.0.1"))) {
            socket.setSoTimeout(5000);
            var executor = Executors.newSingleThreadExecutor();
            try {
                var observed = executor.submit(() -> serve(socket, advertisesAuth));
                var sender = configuredSender(socket.getLocalPort());
                var relay = new AuthenticatedBillingRelay(sender, socket.getLocalPort());
                var message = sender.createMimeMessage();
                message.setFrom("sender@example.invalid");
                message.setRecipients(Message.RecipientType.TO, "recipient@example.invalid");
                message.setText("synthetic fixture");
                if (advertisesAuth) {
                    relay.send(message);
                } else {
                    assertThatThrownBy(() -> relay.send(message)).isInstanceOf(MailException.class);
                }
                assertThat(observed.get(5, TimeUnit.SECONDS)).isEqualTo(
                        advertisesAuth ? new Exchange(true, true, true) : new Exchange(false, false, false));
            } finally {
                executor.shutdownNow();
            }
        }
    }

    private record Exchange(boolean authenticated, boolean envelope, boolean body) {}

    // A generic capture server would accept MAIL and DATA even without AUTH.
    private Exchange serve(ServerSocket server, boolean advertisesAuth) throws IOException {
        try (var socket = server.accept();
             var reader = new BufferedReader(new InputStreamReader(socket.getInputStream(), StandardCharsets.US_ASCII));
             var writer = new PrintWriter(socket.getOutputStream(), true, StandardCharsets.US_ASCII)) {
            socket.setSoTimeout(4000);
            boolean authenticated = false, envelope = false, body = false;
            writer.println("220 fixture ESMTP");
            for (String line; (line = reader.readLine()) != null; ) {
                if (line.startsWith("EHLO")) {
                    writer.println("250-fixture");
                    if (advertisesAuth) writer.println("250-AUTH PLAIN");
                    writer.println("250 SIZE 32768");
                } else if (line.startsWith("AUTH PLAIN")) {
                    authenticated = true;
                    writer.println("235 Authenticated");
                } else if (line.startsWith("MAIL FROM:")) {
                    envelope = true;
                    writer.println("250 Ok");
                } else if (line.startsWith("RCPT TO:")) {
                    writer.println("250 Ok");
                } else if (line.equals("DATA")) {
                    writer.println("354 Enter data");
                    while ((line = reader.readLine()) != null && !line.equals(".")) {
                        // Consume the synthetic message.
                    }
                    body = true;
                    writer.println("250 Accepted");
                } else if (line.equals("QUIT")) {
                    writer.println("221 Bye");
                    break;
                } else {
                    writer.println("500 Unexpected command");
                }
            }
            return new Exchange(authenticated, envelope, body);
        }
    }
}
