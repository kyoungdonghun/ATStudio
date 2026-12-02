"""Start the restricted sales candidate with its own persistent test database."""
import base64
import hashlib
import json
import os
from pathlib import Path
import secrets
import sys
import tempfile

from runtime import H2_HASH, JAR_HASH, check, isolated_app_environment, launch_app


BASE = Path("/opt/atstudio/restricted-mail")
STATE = Path("/var/lib/atstudio-restricted-mail-app")


def app_keys(directory):
    path = directory / "app-keys.json"
    if not path.exists():
        check(not any(directory.glob("accounts.*")), "Database present without its dedicated key file")
        keys = {name: base64.b64encode(secrets.token_bytes(size)).decode("ascii") for name, size in
                (("db", 32), ("jwt", 64), ("syntheticBilling", 32))}
        temp = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", dir=directory, delete=False) as out:
                temp = Path(out.name)
                json.dump(keys, out)
                out.flush()
                os.fsync(out.fileno())
            os.link(temp, path)
        finally:
            if temp:
                temp.unlink(missing_ok=True)
    st = path.lstat()
    check(path.is_file() and not path.is_symlink() and st.st_uid == os.geteuid() and not st.st_mode & 0o077,
          "Private app key file required")
    keys = json.loads(path.read_text())
    for name, length in (("db", 32), ("jwt", 64), ("syntheticBilling", 32)):
        check(len(base64.b64decode(keys[name], validate=True)) == length, "Invalid isolated application keys")
    return keys


def settings(directory, keys, auth_password):
    env = isolated_app_environment()
    env.update({
        "SPRING_DATASOURCE_URL": "jdbc:h2:file:" + str(directory / "accounts") + ";MODE=MySQL",
        "SPRING_DATASOURCE_PASSWORD": keys["db"],
        "SPRING_JPA_HIBERNATE_DDL_AUTO": "update",
        "JWT_SECRET": keys["jwt"],
        "PAYMENT_BILLING_KEY_0_SECRET": keys["syntheticBilling"],
        "MAIL_SMTP_AUTH": "true", "MAIL_USERNAME": "atstudio-app", "MAIL_PASSWORD": auth_password,
        "APP_MAIL_SMTP_EXTERNAL_DELIVERY": "true",
        "MAIL_SMTP_TIMEOUT": "80000",
    })
    return env


def run():
    check(os.geteuid() != 0 and Path.cwd() == STATE.resolve(), "Expected dedicated app service")
    for name, digest in (("app.jar", JAR_HASH), ("h2.jar", H2_HASH)):
        check(hashlib.sha256((BASE / name).read_bytes()).hexdigest() == digest, "Unexpected artifact")
    # The app receives only its SMTP-hop credential. It has no provider reference.
    creds = Path(os.environ["CREDENTIALS_DIRECTORY"])
    check({p.name for p in creds.iterdir()} == {"smtp-auth"}, "Unexpected application credentials")
    launch_app(BASE, settings(STATE, app_keys(STATE), (creds / "smtp-auth").read_text()))


if __name__ == "__main__":
    try:
        run()
    except Exception:
        print("Restricted application startup refused", file=sys.stderr)
        sys.exit(1)
