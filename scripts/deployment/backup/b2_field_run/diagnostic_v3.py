"""Appended inside db_smoke before main. Static codes only, never return log text."""
import tempfile

DIAG = {"rc": 0, "my": [], "client": 0, "category": 0}
MARKS = (
    b"FIXTURE_SOCKET_DENIAL", b"AccessControlException", b"NoClassDefFoundError",
    b"FileNotFoundException", b"UnknownHostException", b"CommunicationsException",
    b"SQLException", b"OutOfMemoryError", b"Could not create the Java Virtual Machine",
    b"error while loading shared libraries", b"Permission denied", b"No such file or directory",
    b"secure-file-priv", b"Failed to find valid data directory", b"Can't create/write to file",
    b"Access denied for user", b"Unrecognized VM option", b"java.lang.SecurityException",
    b"Application run failed", b"BeanCreationException", b"java.lang.InternalError",
)


def classify(raw):
    if type(raw) is not bytes:
        return
    data = raw[-65536:]
    for code in re.findall(rb"\[ERROR\]\s+\[MY-([0-9]{6})\]", data):
        number = int(code)
        if 0 < number < 1000000 and number not in DIAG["my"] and len(DIAG["my"]) < 3:
            DIAG["my"].append(number)
    match = re.search(rb"(?m)^ERROR ([0-9]{4}) \(", data)
    if match:
        DIAG["client"] = int(match[1])
    for index, token in enumerate(MARKS, 1):
        if token in data:
            DIAG["category"] = index
            break


def sample_log(fp):
    fp.seek(max(0, os.fstat(fp.fileno()).st_size - 65536))
    classify(fp.read(65536))


def failed_details(error):
    lines, classes, errno = [], [], 0
    while error is not None and len(classes) < 3:
        if isinstance(error, subprocess.CalledProcessError):
            classes.append("C")
            DIAG["rc"] = error.returncode
            classify(error.stderr)
        elif isinstance(error, subprocess.TimeoutExpired):
            classes.append("T")
            classify(error.stderr)
        elif isinstance(error, OSError):
            classes.append("O")
            errno = error.errno or 0
        elif isinstance(error, ValueError):
            classes.append("V")
        elif isinstance(error, RuntimeError):
            classes.append("R")
        else:
            classes.append("X")
        frame = error.__traceback__
        while frame is not None:
            if frame.tb_frame.f_code.co_filename == __file__ and frame.tb_lineno < 1000:
                lines.append(str(frame.tb_lineno))
            frame = frame.tb_next
        error = error.__cause__ or error.__context__
    rc = DIAG["rc"]
    return "|".join(("HOLD", "".join(classes), ",".join(lines[-6:]) or "0",
                     str(rc if type(rc) is int and abs(rc) < 1000 else 0),
                     str(errno if type(errno) is int and 0 <= errno < 10000 else 0),
                     ",".join(map(str, DIAG["my"])) or "0", str(DIAG["client"]), str(DIAG["category"])))
