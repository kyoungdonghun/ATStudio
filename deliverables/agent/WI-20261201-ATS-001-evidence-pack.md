# WI-20261201-ATS-001 — Isolated application mail lifecycle

Owner: SE. Verified on Windows, 2026-12-01 KST. [Requirement](../user/REQ-20261201-ATS-001.md) and [handoff](WI-20261201-ATS-001-handoff.md).

## Result

The existing sales candidate issued working account links in an isolated H2 database. A synthetic account delivered three messages to a loopback SMTP sink. The run used zero external deliveries and no production credentials. The result does not establish SENS API acceptance, inbox delivery, or a deployed public signup capability.

| Observation | Result |
| --- | --- |
| Register a synthetic individual with mandatory consents | HTTP 201 and exactly one captured signup message |
| Request another verification during cooldown | HTTP 204; zero messages added |
| Request again after 62 seconds | HTTP 204 and a new token |
| Open old verification token, then new token | Old request rejected; new request 200 |
| Request password reset and submit replacement password | Request 200 and reset 200 |
| Try the used token again and try the old password | Both requests rejected |
| Log in with replacement password | 200 |
| Direct SPA GET for both link routes | Each returned 200 with the SPA root |

The second trial used a separate synthetic identity. Its three messages were staged for the provider operator. An initial attempt to reuse the first trial's dummy phone number received 409 before mail delivery. The retry used a fresh dummy phone number and produced all three local messages. The staged reset token was left unused for the inbox recipient. The original signup link expires logically when the resend replaces it. These trials cannot affect the production administrator.

## Reproduction

- Application: `build/WI-20261124-ATS-009/gradle/libs/ATStudio-0.0.1-SNAPSHOT.jar`, SHA-256 `0636bac94982d18d39e64f602eb4435e3dc45e319ba66bea7ee4a5f498916ae1`; Java 17, H2 2.4.240. Use a fresh working directory; launch the existing jar with Spring Boot's `org.springframework.boot.loader.launch.PropertiesLauncher` and H2 on `loader.path`.
- Configuration: bind only `127.0.0.1:19412`, classpath application configuration, H2 memory DB in MySQL mode with Hibernate create-drop and SQL init disabled. Use ephemeral JWT and billing material. Explicitly disable background tasks, audio worker, listening mode and test bootstrap. Set mail transport to SMTP at `127.0.0.1:19125`, synthetic sender, base URL and CORS origin `http://127.0.0.1:19413`.
- UI: start the existing [selling preview](../../scripts/validation/feature-trial/selling-preview.mjs) with a leased standard input. The existing WI013 frontend assets serve both SPA routes and proxy application API requests.
- Run `python -B scripts/validation/feature-trial/mail_lifecycle.py` with the SMTP port free. It checks real application status codes, decodes each MIME message in memory and exercises the tokens without logging them.
- Operator stage: use `--stage DIRECTORY` only with a new empty directory outside the repository protected with the current Windows SID's ACL. File names 1, 2 and 3 respectively contain the original verification, replacement verification and password reset. The writer checks the synthetic destination and exact loopback route, then stages only the subject, body HTML and link. No real recipient is stored in these files. Avoid displaying their values in consoles, transcripts and source control.

## Cleanup and limitations

The capture deletes its three files after 55 minutes or upon a local `finish` marker. For this run a separate watchdog checked both PID and process creation time before stopping the dedicated API and frontend when staging ended; its installation was verified and execution was pending at handoff. It removes the trial application logs following shutdown. The database exists only in the JVM. Remove the trial helper to retire this test; application sources and production settings were not edited.

Inputs include the four Tier 0 standards named in the handoff, security policy, WI-20261124-ATS-007 and WI-20261124-ATS-012 evidence. [Trial implementation](../../scripts/validation/feature-trial/mail_lifecycle.py).
