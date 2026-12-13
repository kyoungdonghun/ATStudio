"""WI035 successor. Appended to the authenticated owner only in the new scratch tree."""


RESETS = []


def trial_role(unit):
    role = getattr(unit, "role", "probe")
    need(role in ("probe", "db", "app"))
    _, group, worker = e.names(unit.trial)
    need(group == unit.group and unit.worker == worker.removesuffix("probe.service") + role + ".service")
    return role


def ready_process(unit, pid, pre, until):
    # systemd can expose its forked PID before changing roots, credentials and executable.
    role = trial_role(unit)
    host = unit if role == "probe" else unit.host
    need(type(pid) is int and pid > 1 and re.fullmatch("[a-f0-9]{32}", unit.invocation))
    key, sub = ("ControlPID", "start-pre") if pre else ("MainPID", "running")
    expected = {"InvocationID": unit.invocation, key: str(pid), "SubState": sub}
    root = Path("/proc") / str(pid)
    argv = ["/usr/bin/python3", "-I", "-B", "-S"]
    if pre:
        argv.append("/opt/lab/wait_work.py")
    elif role == "probe":
        argv.append("/opt/lab/roundtrip.py")
    else:
        argv.extend(["/opt/lab/db_smoke.py", role])
    exact = ("\0".join(argv) + "\0").encode("ascii")
    deadline = min(until, time.monotonic() + 5)
    while time.monotonic() < deadline:
        need(host.same_lock() and fields(unit.worker, *expected) == expected)
        if (root / "exe").samefile("/usr/bin/python3.12"):
            with (root / "cmdline").open("rb") as stream:
                need(stream.read(257) == exact)
            user = unit.process(pid)
            need(host.same_lock() and fields(unit.worker, *expected) == expected
                 and (root / "exe").samefile("/usr/bin/python3.12") and time.monotonic() < deadline)
            return user
        time.sleep(.05)
    raise TimeoutError("EXEC_HOLD")


def stop_worker(unit, timeout):
    # Preserve a failed trial. A failed unit can remain after stop interrupted its control process.
    role = trial_role(unit)
    recovering = sys.exception() is not None
    need(unit.started and re.fullmatch("[a-f0-9]{32}", unit.invocation))
    command("systemctl", "stop", unit.worker, timeout=timeout)
    if not recovering or fields(unit.worker, "ActiveState") != {"ActiveState": "failed"}:
        return
    if role == "probe":
        need(unit.owned(unit.chain))
    else:
        unit.owned()
    unit.check_unit(unit.worker)
    exact = dict(Id=unit.worker, InvocationID=unit.invocation, ActiveState="failed",
                 SubState="failed", MainPID="0", ControlPID="0", Job="")
    status = fields(unit.worker, *exact, "Result")
    result = status.pop("Result")
    need(result in ("signal", "exit-code") and status == exact
         and empty_group(CG / unit.group / unit.worker))
    need(fields(unit.worker, *exact, "Result") == dict(exact, Result=result))
    command("systemctl", "reset-failed", unit.worker)
    RESETS.append(role + "-" + result)
    # Both callers still enforce inactive, no job and an empty group before any release.
