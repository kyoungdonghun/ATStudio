"""Fixed receipt format. All socket checks retain the v7 guard and blocked calls."""
DENIAL_KEYS = ("tomcat_pause", "tomcat_wake", "self_other", "connect", "accept", "lookup",
               "policy", "listen", "exec", "multicast", "unclassified")
WAKE_PREFIX = b"BLOCKED_TOMCAT_LOOPBACK "
BLOCKED_WAKES = {}


def decode_blocks(data):
    found = re.fullmatch(rb"HOLDK\|([01])\|([01])\|(-?[0-9]{1,3})\|([0-9]{33})\|([0-9]{33})\n", data)
    if not found:
        raise ValueError("HOLD")
    def vector(raw):
        return {name: (int(code) if code != b"999" else "999_OR_MORE")
                for name, code in zip(DENIAL_KEYS, re.findall(rb"...", raw), strict=True) if int(code)}
    return dict(signal_boundary=found[1] == b"1", clean_otherwise=found[2] == b"1", rc=int(found[3]),
                prior_or_unproven=vector(found[4]), after=vector(found[5]))


def confirmed_output(role, data):
    if role == "db":
        return data == FINAL["db"]
    if role != "app" or not data.startswith(FINAL["app"] + WAKE_PREFIX) or BLOCKED_WAKES:
        return False
    match = re.fullmatch(rb"(0|[1-9][0-9]{0,2}) (0|[1-9][0-9]{0,2})\n",
                         data[len(FINAL["app"] + WAKE_PREFIX):])
    if not match or max(map(int, match.groups())) >= 999:
        return False
    BLOCKED_WAKES.update(tomcat_pause=int(match[1]), tomcat_wake=int(match[2]))
    return True


BLOCK_DETAIL = []


def check_shutdown(raw, boundary, clean, rc):
    marker = b"FIXTURE_SOCKET_DENIAL"
    marks = list(re.finditer(rb"(?m)^FIXTURE_SOCKET_DENIAL ([a-z_]+)\r?$", raw))
    before = [0] * len(DENIAL_KEYS)
    after = before.copy()
    before[-1] = raw.count(marker) - len(marks)
    signalled = type(boundary) is int and 0 < boundary <= len(raw) and rc in (143, -15)
    for match in marks:
        name = match[1].decode("ascii")
        counts = after if signalled and match.start() >= boundary else before
        counts[DENIAL_KEYS.index(name) if name in DENIAL_KEYS else -1] += 1
    if not clean or any(before) or any(after[2:]) or max(after) >= 999:
        def vector(counts):
            return "".join("%03d" % min(n, 999) for n in counts)
        BLOCK_DETAIL.append("HOLDK|%d|%d|%d|%s|%s" % (
            signalled, bool(clean), rc, vector(before), vector(after)))
        raise ValueError("HOLD")
    BLOCKED_WAKES.update(tomcat_pause=after[0], tomcat_wake=after[1])


def wake_receipt():
    return WAKE_PREFIX.decode("ascii") + "%d %d" % (BLOCKED_WAKES["tomcat_pause"], BLOCKED_WAKES["tomcat_wake"])
