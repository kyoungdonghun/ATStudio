"""Private before/after/idempotence witness for WI005's isolated MySQL clone."""
import argparse
import collections
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import unicodedata
import uuid
from pathlib import Path


class Hold(Exception):
    pass


def check(ok, code):
    if not ok:
        raise Hold(code)


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=True, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


REFS = {
    "TRACK": ("PUBLIC", "tracks", ["audio_file", "stream_audio_file", "pending_audio_file",
                                   "claimed_audio_file", "thumbnail"]),
    "PLAYLIST": ("PUBLIC", "playlists", ["thumbnail"]),
    "ALBUM": ("PUBLIC", "albums", ["thumbnail"]),
    "COMPANY_CERTIFICATION": ("PRIVATE", "company_certification_documents", ["stored_path"]),
    "NOTICE": ("PRIVATE", "notice_attachments", ["file_path"]),
    "QUESTION": ("PRIVATE", "question_attachments", ["file_path"]),
}
JF = ["id", "operation_id", "domain", "mutation_type", "storage_root", "new_key", "old_key",
      "state", "attempt_count", "next_attempt_at", "reason_code", "created_at", "updated_at"]
JF_MUTABLE = {"state", "attempt_count", "next_attempt_at", "reason_code", "updated_at"}


def ident(raw):
    check(re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", raw), "UNSAFE_SQL_IDENTIFIER")
    return "`" + raw + "`"


def encoded(column):
    return "IFNULL(HEX(CAST(" + ident(column) + " AS BINARY)), '~')"


def decode(v):
    return None if v == "~" else bytes.fromhex(v).decode("utf-8")


def safe_key(key):
    check(isinstance(key, str) and key and all(x not in key for x in ("\\", ":", "\x00"))
          and all(x and x.strip() and x not in {".", ".."} for x in key.split("/"))
          and key.split("/")[0] not in {".staging", ".continuity-owner"}, "AMBIGUOUS_STORAGE_KEY")
    return key


def plain_dir(p):
    check(p.is_absolute() and p.resolve(strict=True) == p and p.is_dir(), "AMBIGUOUS_DIRECTORY")


def load_media(roots):
    files = {}
    dirs = set()
    for root, base in roots.items():
        plain_dir(base)
        for parent, names, leaves in os.walk(base, followlinks=False, onerror=lambda _: (_ for _ in ()).throw(Hold("MEDIA_WALK"))):
            for name in names:
                p = Path(parent, name)
                check(stat.S_ISDIR(p.lstat().st_mode), "UNSAFE_MEDIA_DIRECTORY")
                dirs.add(root + "/" + p.relative_to(base).as_posix())
            for leaf in leaves:
                p = Path(parent, leaf)
                s = p.lstat()
                check(stat.S_ISREG(s.st_mode) and s.st_nlink == 1, "UNSAFE_MEDIA_FILE")
                fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW)
                with os.fdopen(fd, "rb") as inp:
                    opened = os.fstat(inp.fileno())
                    check((opened.st_dev, opened.st_ino) == (s.st_dev, s.st_ino), "MEDIA_CHANGED")
                    h = hashlib.sha256()
                    for chunk in iter(lambda: inp.read(1024 * 1024), b""):
                        h.update(chunk)
                    end = os.fstat(inp.fileno())
                    check((s.st_size, s.st_mtime_ns, s.st_ctime_ns) ==
                          (end.st_size, end.st_mtime_ns, end.st_ctime_ns), "MEDIA_CHANGED")
                key = root + "/" + p.relative_to(base).as_posix()
                files[key] = [s.st_size, h.hexdigest()]
    return files, dirs


def sql_reader(args):
    sock = Path(args.socket)
    check(sock.is_absolute() and sock.resolve(strict=True) == sock and stat.S_ISSOCK(sock.stat().st_mode),
          "CLONE_SOCKET")
    # No client option files or TCP fallback. The ops owner also verifies custody
    # of the isolated socket, datadir, namespaces, mounts and sole writer.
    production=getattr(args,"production_identity",None)
    options=["--no-defaults"]
    user=["--user=root"]
    if production:
        options_file=Path(args.mysql_defaults).resolve(strict=True)
        check(options_file==Path(args.mysql_defaults) and options_file.is_file() and
              options_file.stat().st_uid==0 and options_file.stat().st_mode&0o077==0,"PRODUCTION_SQL_OPTIONS")
        options=["--defaults-file="+str(options_file)]
        user=[]
    cmd = ["mysql", *options, "--protocol=socket", "--socket=" + str(sock),
           *user, "--database=" + args.database, "--batch", "--raw", "--skip-column-names"]
    ident(args.database)
    def read(query):
        stmt = "SET SESSION time_zone='+00:00'; START TRANSACTION READ ONLY; " + query + "; COMMIT;"
        out = subprocess.run(cmd, input=stmt.encode(), capture_output=True, timeout=180)
        check(out.returncode == 0, "READ_ONLY_SQL_FAILED")
        return [r.split("\t") for r in out.stdout.decode("utf-8").splitlines()]
    identity = read("SELECT DATABASE(),@@socket,@@datadir,@@server_uuid")[0]
    socket_from_mysql=Path(identity[1])
    check(identity[0]==args.database and socket_from_mysql.is_absolute(),"WRONG_SQL_DESTINATION")
    if args.db_pid:
        # systemd RootDirectory uses a different name for the same Unix socket.
        # Join the reported path under that exact MySQL process's root and
        # compare kernel file identities, not host and chroot spellings.
        proc=Path("/proc")/str(args.db_pid)
        check((proc/"exe").resolve().name=="mysqld","MYSQL_EXECUTABLE")
        if production:
            check(production["dbPid"]==args.db_pid and production["database"]==args.database and
                  production["socket"]==str(sock) and production["dbUuidSha256"]==hashlib.sha256(identity[3].encode()).hexdigest()
                  and production["dbNetnsInode"]==(proc/"ns/net").stat().st_ino
                  and production["dbStartTicks"]==int((proc/"stat").read_text().rpartition(")")[2].split()[19]),
                  "PRODUCTION_MYSQL_IDENTITY")
        else:
            check((proc/"ns/net").stat().st_ino!=Path("/proc/1/ns/net").stat().st_ino,"CLONE_MYSQL_IDENTITY")
        socket_from_mysql=(proc/"root")/str(socket_from_mysql).lstrip("/")
    check(os.path.samefile(socket_from_mysql,sock),"WRONG_SQL_DESTINATION")
    return read, digest([identity,sock.stat().st_dev,sock.stat().st_ino])


def snapshot(read, roots):
    schema = collections.defaultdict(list)
    query = ("SELECT c.table_name,c.column_name,c.column_type,COALESCE(c.collation_name,'-') "
             "FROM information_schema.columns c JOIN information_schema.tables t "
             "ON t.table_schema=c.table_schema AND t.table_name=c.table_name "
             "WHERE c.table_schema=DATABASE() AND t.table_type='BASE TABLE' "
             "ORDER BY c.table_name,c.ordinal_position")
    for table, col, typ, coll in read(query):
        ident(table)
        ident(col)
        schema[table].append([col, typ, coll])
    check(set(JF) == {c[0] for c in schema["storage_mutations"]}, "UNEXPECTED_JOURNAL_SCHEMA")
    tables = {}
    for table, fields in schema.items():
        if table == "storage_mutations":
            continue
        concat = ",".join(encoded(col) for col, _, _ in fields)
        # Hash inside MySQL: raw member, token and payment data never leave the DB.
        rows = sorted(row[0] for row in read("SELECT SHA2(CONCAT_WS('|'," + concat + "),256) FROM " + ident(table)))
        check(all(re.fullmatch(r"[0-9a-f]{64}", x) for x in rows), "BUSINESS_ROW_DIGEST")
        tables[table] = [len(rows), digest(rows)]
    journal = {}
    for raw in read("SELECT " + ",".join(map(encoded, JF)) + " FROM storage_mutations ORDER BY id"):
        check(len(raw)==len(JF),"JOURNAL_COLUMN_COUNT")
        row = dict(zip(JF, map(decode, raw)))
        journal[row["id"]] = row
    refs = collections.defaultdict(set)
    ref_counts = collections.Counter()
    for domain, (root, table, fields) in REFS.items():
        check(set(fields) <= {r[0] for r in schema[table]}, "MISSING_REFERENCE_COLUMN")
        for col in fields:
            for raw, in read("SELECT " + encoded(col) + " FROM " + ident(table) + " WHERE " + ident(col) + " IS NOT NULL"):
                key = decode(raw)
                if key == "":
                    continue
                abskey = root + "/" + safe_key(key)
                refs[abskey].add(domain)
                ref_counts[table + "." + col] += 1
    media, dirs = load_media(roots)
    # Older certification rows can carry a document path as well as child
    # document rows. Current builds normally write a directory here.
    for raw, in read("SELECT " + encoded("document_path") + " FROM company_certifications WHERE document_path IS NOT NULL"):
        key = decode(raw)
        if not key:
            continue
        abskey = "PRIVATE/" + safe_key(key)
        if abskey in media:
            refs[abskey].add("LEGACY_CERTIFICATION_FILE")
        elif abskey not in dirs:
            # Empty directories may legitimately be absent in the backup. A
            # matching journal candidate is ambiguous until explicitly reviewed.
            refs[abskey].add("UNRESOLVED_CERTIFICATION_PATH")
    return dict(schema=digest(schema), tables=tables, journal=journal, files=media,
                refs={k: sorted(v) for k, v in refs.items()}, ref_counts=dict(ref_counts))


def plan(snap, expected=955, done_count=4):
    j, refs, files = snap["journal"], snap["refs"], snap["files"]
    check(len(j) == expected + done_count and sum(r["state"] == "DONE" for r in j.values()) == done_count,
          "COHORT_COUNTS")
    to_remove, reasons = set(), {}
    canonical = {}
    def alias_guard(value):
        folded = unicodedata.normalize("NFKD", value).casefold()
        folded = "".join(c for c in folded if not unicodedata.combining(c)).rstrip(" ")
        check(canonical.setdefault(folded, value) == value, "KEY_COLLATION_ALIAS")
    for key, domains in refs.items():
        alias_guard(key)
        if domains != ["UNRESOLVED_CERTIFICATION_PATH"]:
            check(key in files, "MISSING_REFERENCED_CONTENT")
    for key in files:
        alias_guard(key)
    for rid, row in j.items():
        if row["state"] == "DONE":
            continue
        check(row["state"] == "PREPARED" and row["attempt_count"] == "0" and row["next_attempt_at"] is None,
              "NON_FRESH_COHORT_ROW")
        op = row["operation_id"]
        check(str(uuid.UUID(op)) == op, "INVALID_OPERATION_ID")
        dom, root, typ = row["domain"], row["storage_root"], row["mutation_type"]
        check(dom in REFS and REFS[dom][0] == root, "DOMAIN_ROOT_MISMATCH")
        new = root + "/" + safe_key(row["new_key"]) if row["new_key"] is not None else None
        old = root + "/" + safe_key(row["old_key"]) if row["old_key"] is not None else None
        check(typ in {"CREATE","REPLACE","DELETE"} and bool(new)==(typ in {"CREATE","REPLACE"}) and
              bool(old)==(typ in {"REPLACE","DELETE"}) and new!=old, "UNEXPECTED_MUTATION_SHAPE")
        for k in (new,old):
            if k is None:
                continue
            alias_guard(k)
            if root=="PRIVATE" and k in refs:
                check(set(refs[k]) == {dom}, "AMBIGUOUS_PRIVATE_REFERENCE")
        if typ=="CREATE" and new in refs:
            reason="RECOVERED_CREATE_COMMIT"
        elif typ=="DELETE" and old in refs:
            reason="RECOVERED_DELETE_ROLLBACK"
        elif typ in {"CREATE","REPLACE"} and new not in refs:
            reason="RECOVERED_NEW_DELETE"
            to_remove.update((new,root+"/.staging/"+op+"/"+row["new_key"]))
        elif old in refs:
            reason="SHARED_REFERENCE_RETAINED"
        else:
            reason="RECOVERED_OLD_DELETE"
            to_remove.add(old)
        reasons[rid]=reason
    check(len(reasons)==expected and not to_remove.intersection(refs), "REFERENCED_DELETE_OR_COHORT")
    return {"reasons":reasons,"delete":sorted(to_remove.intersection(files))}


def verify(before, after, planned):
    for key in ("schema","tables","refs","ref_counts"):
        check(before[key]==after[key], "CHANGED_"+key.upper())
    allowed_removals=set(planned["delete"])
    expected_files={k:v for k,v in before["files"].items() if k not in allowed_removals}
    check(expected_files==after["files"], "UNEXPECTED_MEDIA_DELTA")
    check(before["journal"].keys()==after["journal"].keys(),"COHORT_IDS_CHANGED")
    for rid, old in before["journal"].items():
        new=after["journal"][rid]
        if rid not in planned["reasons"]:
            check(old==new,"UNRELATED_JOURNAL_CHANGED")
            continue
        check(all(old[k]==new[k] for k in JF if k not in JF_MUTABLE),"JOURNAL_IDENTITY_CHANGED")
        check(new["state"]=="DONE" and new["reason_code"]==planned["reasons"][rid] and
              new["attempt_count"]==str(int(old["attempt_count"])+1) and new["next_attempt_at"] is None,
              "WRONG_JOURNAL_TERMINAL_RESULT")
        check(new["updated_at"] is not None and old["updated_at"] is not None and
              new["updated_at"]>=old["updated_at"],"JOURNAL_TIME_REVERSED")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase",choices=["before","after","again"])
    for k in ("socket","database","public","private","state"):
        parser.add_argument("--"+k,required=True)
    parser.add_argument("--db-pid",type=int,help="isolated systemd MySQL MainPID, for chroot socket identity")
    parser.add_argument("--current-cohort",action="store_true",help="derive exact fresh PREPARED/DONE counts from the frozen first snapshot")
    parser.add_argument("--production-identity",help="private independent service/DB/media/retention binding; requires exclusive maintenance")
    parser.add_argument("--mysql-defaults",help="root-only local MySQL options file for the bound production socket")
    a=parser.parse_args()
    os.umask(0o077)
    state=Path(a.state)
    roots={"PUBLIC":Path(a.public),"PRIVATE":Path(a.private)}
    if a.production_identity:
        fp=Path(a.production_identity)
        check(a.current_cohort and a.db_pid and a.mysql_defaults and fp==fp.resolve(strict=True) and
              fp.is_file() and fp.stat().st_uid==0 and fp.stat().st_mode&0o077==0,"PRODUCTION_BINDING_FILE")
        spec=json.loads(fp.read_bytes());a.production_identity=spec
        check(spec["kind"]=="production" and spec["public"]==a.public and spec["private"]==a.private
              and spec["witnessState"]==a.state and spec["mysqlDefaults"]==a.mysql_defaults,
              "PRODUCTION_PATH_BINDING")
    else:
        check(a.mysql_defaults is None,"CLONE_CREDENTIAL_SCOPE")
    check(state.is_absolute() and all(p.is_absolute() for p in roots.values()),"ABSOLUTE_DESTINATIONS")
    paths=sorted([state.resolve(),*(p.resolve() for p in roots.values())],key=lambda x:len(x.parts))
    check(all(x!=y and x not in y.parents for i,x in enumerate(paths) for y in paths[i+1:]),"OVERLAPPING_DESTINATIONS")
    state.mkdir(mode=0o700,exist_ok=True)
    plain_dir(state)
    check(state.stat().st_mode&0o077==0,"PRIVATE_STATE_PERMS")
    out=state/(a.phase+".json")
    check(not out.exists(),"WITNESS_PHASE_ALREADY_RECORDED")
    read,identity=sql_reader(a)
    binding=digest([identity,str(roots["PUBLIC"]),str(roots["PRIVATE"]),a.production_identity]) if a.current_cohort else digest([identity,str(roots["PUBLIC"]),str(roots["PRIVATE"])])
    snap=snapshot(read,roots)
    if a.phase=="before":
        if a.current_cohort:
            counts=collections.Counter(row["state"] for row in snap["journal"].values())
            check(set(counts)<= {"PREPARED","DONE"},"COHORT_REQUIRES_REVIEW")
            planned=plan(snap,expected=counts["PREPARED"],done_count=counts["DONE"])
        else:
            planned=plan(snap)
    else:
        saved=json.loads((state/"before.json").read_text())
        check(binding==saved["binding"],"CHANGED_CLONE_BINDING")
        planned=saved["planned"]
        verify(saved["snapshot"],snap,planned)
        if a.phase=="again":
            first=json.loads((state/"after.json").read_text())
            check(first["binding"]==binding and snap==first["snapshot"],"SECOND_PASS_CHANGED")
    payload={"binding":binding,"snapshot":snap,"planned":planned}
    with out.open("x",encoding="utf-8") as f:
        json.dump(payload,f,ensure_ascii=True,separators=(",",":"))
    print(json.dumps({"phase":a.phase,"result":"PASS","schemaTables":len(snap["tables"])+1,
                      "businessRows":sum(v[0] for v in snap["tables"].values()),"cohort":len(planned["reasons"]),
                      "cohortDigest":digest(sorted(planned["reasons"])),"plannedFileRemovals":len(planned["delete"]),
                      "expectedReasons":dict(collections.Counter(planned["reasons"].values())),
                      "fileCount":len(snap["files"]),"fileBytes":sum(v[0] for v in snap["files"].values()),
                      "stateDigest":digest(snap),"refCounts":snap["ref_counts"]},sort_keys=True))


if __name__=="__main__":
    try:
        main()
    except Exception as err:
        print(json.dumps({"result":"HOLD","code":str(err) if isinstance(err,Hold) else type(err).__name__}))
        sys.exit(1)
