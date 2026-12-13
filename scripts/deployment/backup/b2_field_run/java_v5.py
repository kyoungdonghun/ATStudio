"""Closed codes shared by the isolated app worker and the trusted decoder."""
CLASSES = (
    "unknown", "java.lang.IllegalStateException", "java.lang.IllegalArgumentException",
    "java.lang.RuntimeException", "java.lang.SecurityException", "java.lang.NoClassDefFoundError",
    "java.lang.UnsatisfiedLinkError", "java.lang.NullPointerException", "java.lang.InternalError",
    "java.io.IOException", "java.io.FileNotFoundException", "java.nio.file.AccessDeniedException",
    "java.nio.file.ReadOnlyFileSystemException", "java.nio.file.FileSystemException",
    "java.nio.file.NoSuchFileException", "java.net.UnknownHostException", "java.net.SocketException",
    "java.net.BindException", "java.net.ConnectException", "java.sql.SQLException",
    "java.sql.SQLSyntaxErrorException", "java.sql.SQLNonTransientConnectionException",
    "com.mysql.cj.jdbc.exceptions.CommunicationsException", "java.time.zone.ZoneRulesException",
    "org.springframework.beans.factory.BeanCreationException",
    "org.springframework.beans.factory.UnsatisfiedDependencyException",
    "org.springframework.beans.BeanInstantiationException", "org.springframework.context.ApplicationContextException",
    "org.springframework.boot.web.server.WebServerException", "org.springframework.dao.DataAccessResourceFailureException",
    "org.hibernate.exception.JDBCConnectionException", "org.hibernate.tool.schema.spi.SchemaManagementException",
    "jakarta.persistence.PersistenceException", "java.lang.ExceptionInInitializerError",
)
FRAMES = ("unknown",) + tuple(
    "com.atstudio.atstudio." + cls + "." + method
    for cls, methods in (
        ("service.storage.StorageCaptureMailbox", "<init> directory secure rejected"),
        ("service.storage.StorageContinuityGuard", "<init> failure persist bindRoots"),
        ("service.storage.LocalStorageService", "init initializeRoot validateExplicitRootRequirement"),
        ("config.StorageIntegrityStartupGuard", "run"), ("config.AcceptanceStartupGuard", "run validate refuse"),
    ) for method in methods.split()
) + (
    "java.nio.file.Files.createDirectory", "java.nio.file.Files.createDirectories",
    "java.nio.file.Files.createTempDirectory", "java.nio.file.Files.getOwner",
    "sun.nio.fs.UnixException.translateToIOException", "sun.nio.fs.UnixException.rethrowAsIOException",
    "java.net.InetAddress.getLocalHost", "java.net.ServerSocket.bind", "java.time.ZoneId.of",
    "org.springframework.boot.SpringApplication.run",
    "org.springframework.beans.factory.support.AbstractAutowireCapableBeanFactory.initializeBean",
    "org.springframework.beans.factory.support.ConstructorResolver.instantiate",
)
ISSUES = (
    ("UNKNOWN", b""), ("MAILBOX", b"Private capture control rejected"),
    ("CONTINUITY", b"Storage continuity state unavailable"),
    ("ROOTS", b"Storage roots could not be initialized"), ("INTEGRITY", b"Storage integrity startup audit failed"),
    ("READ_ONLY", b"Read-only file system"), ("DENIED", b"Permission denied"),
    ("CREATE", b"Unable to create"), ("CREATE_DIR", b"Failed to create"),
    ("HOST", b"UnknownHostException"), ("PORT", b"Address already in use"),
    ("SERVER", b"Unable to start web server"), ("CONNECTION", b"Communications link failure"),
    ("DB_COMMAND", b"command denied to user"), ("DB_ACCESS", b"Access denied for user"),
    ("SCHEMA", b"Schema-validation"), ("TIMEZONE", b"Unknown time-zone"),
    ("ZONE_RULE", b"ZoneRulesException"), ("SOCKET", b"FIXTURE_SOCKET_DENIAL"),
    ("ACCEPTANCE", b"Acceptance startup refused"), ("SECURITY", b"SecurityException"),
    ("JAVA_HOME", b"java.home"), ("LIBRARY", b"error while loading shared libraries"),
    ("MEMORY", b"OutOfMemoryError"), ("CONFIG", b"Could not resolve placeholder"),
)
IDENTITIES = ("UNOBSERVED", "MATCH", "NUMERIC_MISMATCH", "OTHER_MISMATCH")


def decode_java(data):
    match = re.fullmatch(rb"HOLDJ\|([CTOVRX]{1,3})\|([0-9]{1,3}(?:,[0-9]{1,3}){0,5})\|(-?[0-9]{1,3})"
                         rb"\|([0-9]{1,4})\|([0-3])\|([0-9]{8})\|([0-9]{24})\|([0-9]{6})\n", data)
    if not match:
        raise ValueError("HOLD")
    types_, lines, rc, err, identity, causes, frames, issues = match.groups()
    return dict(types=types_.decode(), lines=lines.decode(), rc=int(rc), errno=int(err),
                identity=IDENTITIES[int(identity)],
                causes=[CLASSES[int(item)] for item in re.findall(rb"..", causes) if int(item)],
                frames=[FRAMES[int(item[:2])] + "#" + str(int(item[2:]))
                        for item in re.findall(rb"......", frames) if int(item[:2])],
                issues=[ISSUES[int(item)][0] for item in re.findall(rb"..", issues) if int(item)])


JAVA = {"identity": 0, "causes": "00000000", "frames": "0" * 24, "issues": "000000"}


def classify_java(data):
    raw = data[-65536:]
    lines = raw.decode("utf-8", errors="replace").splitlines()
    causes, frames, issues = [], [], []
    for line in lines:
        match = re.match(r"\s*Caused by: ([A-Za-z0-9_.$]+)(?::|$)", line)
        if match and match[1] in CLASSES:
            causes.append(CLASSES.index(match[1]))
        match = re.match(r"\s*at (?:java.base/)?([A-Za-z0-9_.$<>]+)\([^:()]+:([0-9]{1,4})\)", line)
        if match and match[1] in FRAMES:
            frames.append((FRAMES.index(match[1]), int(match[2])))
    project = list(dict.fromkeys(pair for pair in frames if FRAMES[pair[0]].startswith("com.atstudio.")))
    frames = list(dict.fromkeys(project + frames[-4:]))[:4]
    for index, (_, token) in enumerate(ISSUES):
        if index and token in raw:
            issues.append(index)
    JAVA["causes"] = "".join("%02d" % n for n in causes[-4:]).ljust(8, "0")
    JAVA["frames"] = "".join("%02d%04d" % pair for pair in frames).ljust(24, "0")
    JAVA["issues"] = "".join("%02d" % n for n in issues[:3]).ljust(6, "0")


def java_failure(error):
    original = failed_details(error).split("|")
    return "|".join(["HOLDJ", *original[1:5], str(JAVA["identity"]), JAVA["causes"], JAVA["frames"], JAVA["issues"]])


def identity_probe():
    import base64
    import hashlib
    code = base64.b64decode(PROBE_BYTES, validate=True)
    require(hashlib.sha256(code).hexdigest() == PROBE_HASH and os.getuid() == WORK.stat().st_uid)
    path = WORK / "FixtureIdentity.class"
    with path.open("xb") as out:
        require(out.write(code) == len(code))
    first = path.lstat()
    require(first.st_nlink == 1 and first.st_uid == os.getuid() and stat.S_IMODE(first.st_mode) == 0o600)
    command = ["/usr/bin/java", "-Xmx48m", "-XX:ActiveProcessorCount=1", "-Duser.home=/work",
               "-Djava.io.tmpdir=/work", "-Xbootclasspath/a:/opt/lab", "-Djava.security.manager=FixtureSockets",
               f"-Dfixture.db={DB}", f"-Dfixture.web={WEB}", "-Djava.net.preferIPv4Stack=true",
               "-cp", "/work", "FixtureIdentity"]
    check = subprocess.run(command, cwd=WORK, env=dict(ENV, FIXTURE_MACHINE=socket.gethostname()), timeout=12,
                           stdin=subprocess.DEVNULL, capture_output=True, check=True)
    require(b"FIXTURE_SOCKET_POLICY_READY" in check.stderr and b"FIXTURE_SOCKET_DENIAL" not in check.stderr)
    require(os.path.samestat(first, path.lstat()) and path.lstat().st_nlink == 1 and path.read_bytes() == code)
    path.unlink()
    choices = {(value + "\n").encode(): i for i, value in enumerate(IDENTITIES) if i}
    require(check.stdout in choices)
    JAVA["identity"] = choices[check.stdout]
