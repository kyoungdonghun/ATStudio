"""WI060. Private admission recovery point. Caller owns the fence, authority, claims and media."""
import io
import json
import os
import re
import uuid

if __package__:
    from ..b2_data_transition import guard, relay, shadow
else:
    import guard
    import relay
    import shadow

require, sha = guard.require, guard.sha
JAR = "39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876"
FORMAT = "ATSTUDIO-B2-INITIAL-DB-V1"
LIMIT = 32*1024**2
SEED = b"INSERT INTO b2_trial_control (id, closed_at) VALUES (1, NULL);"
FILES = {"database.sql": LIMIT, "bindings.json": 4096, "counters.json": 8192}


def encoded(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"))+"\n").encode("ascii")


def counters(q, tables):
    # Never infer the next value from MAX(id). Include an explicit null for non-identity tables.
    rows = q("""SELECT t.table_name, COUNT(c.column_name), COALESCE(t.auto_increment,0)
        FROM information_schema.tables t LEFT JOIN information_schema.columns c
        ON t.table_schema=c.table_schema AND t.table_name=c.table_name AND c.extra LIKE '%auto_increment%'
        WHERE t.table_schema=DATABASE() GROUP BY t.table_name,t.auto_increment ORDER BY t.table_name;""")
    result = {}
    for line in rows.splitlines():
        name, auto, number = line.split("\t")
        require(name in tables and name not in result and auto in ("0","1") and number.isdigit(), "COUNTER")
        value = int(number)
        if auto == "1" and value == 0:
            # A just-created empty InnoDB table can report 0 before opening its first sequence.
            ddl = q(f"SHOW CREATE TABLE `{name}`;")
            require(name in guard.EXTRA and "AUTO_INCREMENT=" not in ddl
                    and q(f"SELECT COUNT(*) FROM `{name}`;") == "0", "UNINITIALIZED")
            value = 1
        require((auto == "0" and value == 0) or (auto == "1" and 0 < value < 2**63), "COUNTER")
        result[name] = value or None
    require(set(result)==set(tables) and len(result)==52 and sum(bool(n) for n in result.values())==44,
            "COUNTER_SET")
    return result


def _ledger(latest, seal):
    # A tuple is supplied only by the owner's independent freshness verifier, never by the dump.
    require(type(latest) is tuple and len(latest)==2, "FRESHNESS")
    raw, head = latest
    require(type(raw) is bytes and type(head) is str and len(raw) <= LIMIT
            and raw.startswith(guard.HEADER) and raw.endswith(b"\n"), "LEDGER")
    chain = guard.EMPTY
    keys = set()
    first = None
    for index, row in enumerate(io.BytesIO(raw[len(guard.HEADER):])):
        pattern = rb"PILOT:[a-f0-9]{64}" if index == 0 else rb"[a-f0-9]{64}"
        match = re.fullmatch(b"("+pattern+rb") ([a-f0-9]{64})\n",row)
        require(match and match[1] not in keys, "EVENT")
        chain = sha(chain.encode()+b":"+match[1])
        require(chain == match[2].decode(), "CHAIN")
        if index == 0:
            first = guard.HEADER+row
            require(chain == seal, "SEAL")
        else:
            keys.add(match[1])
    require(first and head == chain, "FRESHNESS")
    return first


def _remaining(q, raw):
    """Recompute the original cohort expected to survive offline replay."""
    deleted = {row.split(b" ",1)[0] for row in io.BytesIO(raw[len(guard.HEADER):])}
    survivors, retired = [], []
    for row in q("SELECT user_id,trial_key FROM b2_trial_members ORDER BY user_id;").splitlines():
        number,key = row.split("\t")
        if sha(("trial-key:"+key).encode("ascii")).encode("ascii") in deleted:
            retired.append(str(int(number)))
        else:
            survivors.append(row)
    require(len(survivors)+len(retired)==30,"REPLAY_BASE")
    return survivors,retired


def _dump(q, order, rows):
    # Match the independent SQL-side row hash with WI057's validated, ordered hex projection.
    columns = {t: [] for t in order}
    for line in q("SELECT table_name,column_name FROM information_schema.columns "
                  "WHERE table_schema=DATABASE() ORDER BY table_name,ordinal_position;").splitlines():
        table, name = line.split("\t")
        require(table in columns and re.fullmatch("[a-z0-9_]+",name), "COLUMN")
        columns[table].append(name)
    require(all(columns.values()), "COLUMNS")
    reads, hashes = [], []
    for table,names in columns.items():
        projection = ",".join(f"HEX(CAST(`{n}` AS BINARY))" for n in names)
        reads.append(f"SELECT '{table}',{projection} FROM `{table}`;")
        hashes.append(f"SELECT '{table}',SHA2(JSON_ARRAY({projection}),256) FROM `{table}`;")
    proof = sorted(q("\n".join(hashes)).splitlines())
    require(len(proof)==rows, "ROWS")
    expected = guard.Baseline(order, sha("\n".join(proof).encode()), rows, 0)
    rank = {t:i for i,t in enumerate(order)}
    data = sorted(q("\n".join(reads)).splitlines(), key=lambda s:(rank[s.partition("\t")[0]],s))
    return relay._relay_rows("\n".join(data), columns, expected, LIMIT-1024)


def _private_write(directory, files):
    require(not any(directory.iterdir()), "NONEMPTY_OUTPUT")
    for name, raw in files.items():
        require(name in FILES and 0 < len(raw) <= FILES[name], "SIZE")
        fd = os.open(directory/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"wb") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
    if os.name == "posix":
        fd = os.open(directory, os.O_RDONLY|os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def read_verified(directory, trusted):
    initial = relay._directory(directory)
    require(set(p.name for p in directory.iterdir())==set(FILES), "FILES")
    parts = {}
    for name, bound in FILES.items():
        path = directory/name
        before = relay._identity(path)
        require(path.stat().st_nlink == 1 and 0 < before[3] <= bound, "SIZE")
        with path.open("rb") as f:
            parts[name] = f.read(bound+1)
        require(len(parts[name]) == before[3] and relay._identity(path)==before, "INPUT_DRIFT")
    require(relay._directory(directory)==initial and sha(parts["bindings.json"])==trusted, "ROOT")
    manifest = json.loads(parts["bindings.json"])
    require(encoded(manifest)==parts["bindings.json"] and manifest["version"]==FORMAT
            and manifest["jar_sha256"]==JAR and manifest["schema_sha256"]==guard.B2_DDL
            and manifest["pilots"]==30 and manifest["tables"]==52
            and sha(parts["database.sql"])==manifest["database_sha256"]
            and sha(parts["counters.json"])==manifest["counters_sha256"], "BINDINGS")
    return parts,manifest


class Point:
    """One authenticated endpoint. Original and restore use different instances and owner contexts."""
    _run = relay._Bound._run
    limit = LIMIT
    dump = None

    def __init__(self, endpoint, schema, mysql, work, authority, fence, ddl, migrations):
        require(re.fullmatch("[a-z][a-z0-9_]{0,62}",schema) and schema not in
                ("mysql","information_schema","performance_schema","sys"),"SCHEMA")
        require(str(uuid.UUID(endpoint.server_uuid))==endpoint.server_uuid, "UUID")
        require(sha(ddl)==relay.SCHEMA_PIN,"DDL")
        self.steps = [ddl]
        for name,pin in guard.STEPS:
            data = (migrations/name).read_bytes()
            require(sha(data)==pin,"MIGRATION")
            self.steps.append(data)
        require(self.steps[-1].count(SEED)==1,"SEED")
        self.steps[-1] = self.steps[-1].replace(SEED,b"")
        self.order = tuple(re.findall(r"^CREATE TABLE ([a-z0-9_]+)", b"\n".join(self.steps).decode(),re.M))
        require(len(set(self.order))==len(self.order)==52,"ORDER")
        self.db,self.schema,self.mysql,self.work = endpoint,schema,mysql,work
        self._authority,self._fence = authority,fence
        self.env = {"HOME":str(work),"MYSQL_TEST_LOGIN_FILE":str(work/"unused-login-path")}
        if os.name=="nt":
            self.env["SystemRoot"] = os.environ["SystemRoot"]
        self._files = {p:relay._identity(p) for p in (mysql,endpoint.defaults)}
        self._work = relay._directory(work)
        self.check_fence()

    def check_fence(self):
        require(self._authority() is True and self._fence() is True, "FENCE")
        require(all(relay._identity(p)==stamp for p,stamp in self._files.items())
                and relay._directory(self.work)==self._work
                and not os.path.lexists(self.env["MYSQL_TEST_LOGIN_FILE"]), "INPUT_DRIFT")
        return True

    def _read(self, sql):
        require(all(part.lstrip().startswith(("SELECT ","SHOW ")) for part in sql.split(";")
                    if part.strip()), "READ")
        return shadow.Copy._query(self,self.db,"START TRANSACTION READ ONLY;\n"+sql+"\nROLLBACK;")

    def _contents(self, sealed, grants, original=None):
        q = self._read
        base = guard.snapshot(q,True)
        settings = shadow.Copy._settings(q)
        if original is not None:
            require(base==original.baseline and settings==original.settings and
                    shadow.next_ids(q,base.tables)==original.next_ids,"ORIGINAL")
        members = tuple(map(int,q("SELECT user_id FROM b2_trial_members ORDER BY user_id;").splitlines()))
        guard.compare(q,base,sealed,members)
        require(len(members)==30 and re.fullmatch("[a-f0-9]{64}",grants),"ROSTER")
        roster = "B1-ISSUANCE-V1\n"+"".join(str(n)+"\n" for n in members)
        rows = base.rows+31
        before = encoded(counters(q,self.order))
        raw = _dump(q,self.order,rows)
        require(before==encoded(counters(q,self.order)), "NEXT_DRIFT")
        manifest = dict(version=FORMAT, tables=52, pilots=30, rows=rows, published=base.published,
                jar_sha256=JAR, schema_sha256=guard.B2_DDL, settings_sha256=sha(settings.encode()),
                original_rows_sha256=base.commitment, database_sha256=sha(raw), counters_sha256=sha(before),
                seal_head=sealed.split()[-1].decode(), roster_sha256=sha(roster.encode()),grants_sha256=grants)
        return {"database.sql":raw,"counters.json":before,"bindings.json":encoded(manifest)}

    def capture(self, directory, original, roster_hash, grants_hash, latest):
        self.check_fence()
        root = relay._directory(directory)
        proof = latest()
        require(type(proof) is tuple and len(proof)==2 and _ledger(proof,proof[1])==proof[0]
                and isinstance(original,shadow.Capture),"AUTHORITY")
        files = self._contents(proof[0],grants_hash,original)
        require(json.loads(files["bindings.json"])["roster_sha256"]==roster_hash, "ROSTER")
        require(latest()==proof and self.check_fence() and relay._directory(directory)==root,"DRIFT")
        _private_write(directory,files)
        digest = sha(files["bindings.json"])
        require(read_verified(directory,digest)[0]==files and latest()==proof and self.check_fence(),"READBACK")
        return digest

    def restore_once(self, directory, trusted, latest, replay):
        """Trusted root pin must be independent of restored files. Never start a live service here."""
        files,meta = read_verified(directory,trusted)
        proof = latest()
        sealed = _ledger(proof,meta["seal_head"])
        q = self._read
        require(sha(shadow.Copy._settings(q).encode())==meta["settings_sha256"],"SETTINGS")
        require(q("SHOW TABLES;")=="" and q("SELECT (SELECT COUNT(*) FROM information_schema.events "
                "WHERE event_schema=DATABASE()) + (SELECT COUNT(*) FROM information_schema.routines "
                "WHERE routine_schema=DATABASE());")=="0","NONEMPTY")
        require(latest()==proof and self.check_fence(), "FRESHNESS")
        shadow.Copy._claim(self)
        for ddl in self.steps:
            shadow.Copy._query(self,self.db,ddl)
        require(set(guard.tables(q,True))==set(self.order),"SHAPE")
        shadow.Copy._query(self,self.db,files["database.sql"])
        desired = json.loads(files["counters.json"])
        for table, n in counters(q,self.order).items():
            target = desired[table]
            if target != n:
                require(type(n) is int and type(target) is int and n < target < 2**63,"NEXT_HIGH")
                shadow.Copy._query(self,self.db,f"ALTER TABLE `{table}` AUTO_INCREMENT={target};")
        require(self._contents(sealed,meta["grants_sha256"])==files,"FULL_DRIFT")
        survivors,retired = _remaining(q,proof[0])
        require(latest()==proof and self.check_fence(), "FRESHNESS")
        require(replay(proof) is True, "REPLAY")
        require(q("SELECT user_id,trial_key FROM b2_trial_members ORDER BY user_id;").splitlines()
                == survivors, "RETENTION_DRIFT")
        if retired:
            ids = ",".join(retired)
            for table in ("users","user_subscriptions","licenses","track_downloads"):
                column = "id" if table=="users" else "user_id"
                require(q(f"SELECT COUNT(*) FROM {table} WHERE {column} IN ({ids});")=="0","REVIVED")
        require(latest()==proof and self.check_fence() and counters(q,self.order)==desired and
                q("SELECT erasure_head FROM b2_trial_control WHERE id=1 AND closed_at IS NULL;")==proof[1]
                and q("SELECT COUNT(*) FROM b2_trial_file_cleanup;")=="0","FINAL")
