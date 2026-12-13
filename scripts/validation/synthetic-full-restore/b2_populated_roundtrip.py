"""WI022. Second disposable snapshot with data in every B2 table. No workers."""
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b2_ledger_roundtrip as trial
from b2_ledger_roundtrip import require, sandbox

NOTICE = "notices/attachments/" + "e" * 32 + ".txt"
PENDING = "questions/attachments/" + "f" * 32 + ".txt"
BODY = b"fixture notice attachment\n"
WAITING = b"fixture pending removal\n"

# Relational records only. These literal fixture rows never reach a provider,
# a scheduler or a Spring application. The pending queue deliberately remains pending.
SUPPLEMENT = f"""
START TRANSACTION;
INSERT INTO notices(id,user_id,title,content) VALUES(1,1,'Fixture','Notice');
INSERT INTO notice_attachments(notice_id,original_name,file_path,file_size)
 VALUES(1,'fixture.txt','{NOTICE}',{len(BODY)});
INSERT INTO site_settings(setting_key,setting_value)
 VALUES('listening.catalog.v1','{{"revision":1,"trackIds":[1]}}');
INSERT INTO storage_mutations(operation_id,domain,mutation_type,storage_root,new_key,state)
 VALUES('12345678-1234-4234-8234-123456789abc','NOTICE','CREATE','PRIVATE','{NOTICE}','DONE');
INSERT INTO b2_trial_file_cleanup(storage_root,file_key) VALUES('PRIVATE','{PENDING}');
INSERT INTO subscription_price_changes(id,subscription_id,billing_cycle,previous_amount,new_amount,effective_on,announced_by)
 VALUES(1,1,'MONTHLY',1000,1100,'2027-02-01',1);
INSERT INTO subscription_price_decisions(owner_id,change_id,choice,recorded_at)
 VALUES(2,1,'ACCEPT','2026-12-12 12:00:00.123456');
INSERT INTO billing_agreements(id,user_id,provider,status,provider_customer_key,last_charged_at,cancelled_at)
 VALUES(1,2,'TOSS','CANCELLED','synthetic-customer','2026-12-01','2026-12-02');
INSERT INTO payment_orders(id,order_id,user_id,purpose,provider,status,subscription_id,user_subscription_id,
 billing_agreement_id,billing_cycle,amount,pg_transaction_id,expires_at,confirmed_at)
 VALUES(1,'synthetic-order',2,'SUBSCRIBE','TOSS','DONE',1,1,1,'MONTHLY',1000,'fixture-payment',
 '2026-12-01 00:15:00','2026-12-01');
INSERT INTO subscription_payments(id,user_id,user_subscription_id,subscription_id,payment_order_id,
 billing_agreement_id,billing_cycle,provider,amount,payment_status,pg_transaction_id)
 VALUES(1,2,1,1,1,1,'MONTHLY','TOSS',1000,'REFUND','fixture-payment');
INSERT INTO payment_receipts(id,payment_order_id,subscription_payment_id,user_id,provider,type,status,
 provider_payment_key,issued_at,cancelled_at)
 VALUES(1,1,1,2,'TOSS','PAYMENT_RECEIPT','CANCELLED','fixture-payment','2026-12-01','2026-12-02');
INSERT INTO payment_refunds(id,subscription_payment_id,payment_order_id,user_id,provider,status,amount,
 reason_code,idempotency_key,provider_payment_key,requested_by,executed_at)
 VALUES(1,1,1,2,'TOSS','SUCCEEDED',1000,'CUSTOMER_REQUEST','fixture-refund','fixture-payment',1,'2026-12-02');
INSERT INTO payment_entitlement_corrections(payment_refund_id,subscription_payment_id,payment_order_id,
 user_subscription_id,user_id,provider,before_subscription_id,before_billing_cycle,before_status,before_expires_at,
 target_subscription_id,target_billing_cycle,target_status,target_expires_at,requested_by)
 VALUES(1,1,1,1,2,'TOSS',1,'MONTHLY','ACTIVE','2027-01-01',1,'MONTHLY','CANCELLED','2026-12-02',1);
INSERT INTO admin_subscription_corrections(user_subscription_id,user_id,billing_agreement_id,status,
 before_subscription_id,before_billing_cycle,before_status,before_expires_at,target_subscription_id,target_billing_cycle,
 target_status,target_expires_at,reason_note,requested_by)
 VALUES(1,2,1,'CANCELLED',1,'MONTHLY','ACTIVE','2027-01-01',1,'MONTHLY','ACTIVE','2027-01-02','fixture',1);
INSERT INTO admin_operation_audit_logs(action,target_type,target_id,actor_user_id,outcome)
 VALUES('NOTICE_CREATE','NOTICE',1,1,'SUCCESS');
INSERT INTO payment_reconciliation_incidents(id,dedupe_key,issue_type,status,payment_order_id,billing_agreement_id,
 user_id,order_id,provider,first_detected_at,last_detected_at,resolved_at)
 VALUES(1,'synthetic-incident','PROVIDER_LOOKUP_FAILED','RESOLVED',1,1,2,'synthetic-order','TOSS',
 '2026-12-01','2026-12-01','2026-12-02');
INSERT INTO payment_operation_audit_logs(action,target_type,target_id,actor_user_id,target_user_id,payment_order_id,
 subscription_payment_id,reconciliation_incident_id,provider,order_id,before_status,after_status)
 VALUES('RECONCILIATION_INCIDENT_STATUS_UPDATE','RECONCILIATION_INCIDENT',1,1,2,1,1,1,'TOSS','synthetic-order',
 'OPEN','RESOLVED');
INSERT INTO payment_settlement_import_attempts(key_digest,actor_user_id,state,total_rows,imported_rows,completed_at)
 VALUES(SHA2('synthetic-batch',256),1,'COMPLETED',1,1,'2026-12-03');
INSERT INTO payment_settlements(source,provider,status,deduplication_key,import_batch_key,provider_payment_key,order_id,
 payment_order_id,subscription_payment_id,user_id,gross_amount,refund_amount,net_settlement_amount,settlement_base_date)
 VALUES('CSV_MANUAL','TOSS','MATCHED',SHA2('synthetic-row',256),SHA2('synthetic-batch',256),'fixture-payment',
 'synthetic-order',1,1,2,1000,1000,0,'2026-12-03');
COMMIT;
"""


def audit(query, tables):
    require(sorted(query("SHOW TABLES")) == tables, "B2 tables")
    require(query("SELECT @@foreign_key_checks") == ["1"], "FK checks")
    links = query("""
        SELECT table_name,column_name,referenced_table_name,referenced_column_name
        FROM information_schema.key_column_usage
        WHERE table_schema=DATABASE() AND referenced_table_name IS NOT NULL
        ORDER BY table_name,column_name,referenced_table_name,referenced_column_name
    """)
    checks = []
    for link in links:
        require(re.fullmatch(r"[a-z_0-9]+(?:\t[a-z_0-9]+){3}", link), "FK metadata")
        child, column, parent, key = link.split("\t")
        require(child in tables and parent in tables, "FK scope")
        checks.append(f"SELECT COUNT(*) FROM {child} c LEFT JOIN {parent} p ON c.{column}=p.{key} "
                      f"WHERE c.{column} IS NOT NULL AND p.{key} IS NULL;")
    require(links and query("\n".join(checks)) == ["0"] * len(links), "orphaned references")
    require(query("SELECT file_key FROM b2_trial_file_cleanup WHERE storage_root='PRIVATE'") == [PENDING],
            "pending cleanup")
    require(query(f"SELECT file_path FROM notice_attachments WHERE file_size={len(BODY)}") == [NOTICE],
            "notice attachment")
    return links


def run(base, cp, schema):
    tables = sorted(re.findall(r"^CREATE TABLE ([a-z0-9_]+)", schema.decode("utf-8"), re.M))
    require(len(set(tables)) == len(tables) == 52, "schema identity")
    db = "ats_erasure_" + secrets.token_hex(8)
    source, clone = trial.workspace(base / "source"), trial.workspace(base / "clone")
    before, restored = source / "before", clone / "restored"
    with sandbox.database(source, "fixture", sandbox.env_for(source)) as instance:
        sql, query, dump, exercise = trial.session(source, cp, db, *instance)
        sql(schema, db)
        source_id, = query("SELECT @@server_uuid")
        exercise("prepare", "before")
        for name, data in ((NOTICE, BODY), (PENDING, WAITING)):
            path = before / "private" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        sql(SUPPLEMENT.encode("ascii"), db)
        links = audit(query, tables)
        raw = dump()
        hashes = trial.table_hashes(raw, db, tables)
        (before / "database.sql").write_bytes(raw)
        expected = trial.manifest(before)
        require(len(expected) == 9 and sum(n.startswith("private/") for n in expected) == 4
                and sum(n.startswith("public/") for n in expected) == 4, "populated inventory")
        cmd, snapshot = trial.check_capture(base, before, expected)
    print("PASS populated source stopped", flush=True)
    sandbox.run([*cmd, "restore", snapshot, "--target", restored, "--verify"], base, sandbox.env_for(base))
    require(trial.manifest(restored) == expected, "restored inventory")
    recovered = (restored / "database.sql").read_bytes()
    require(raw == recovered, "SQL integrity")
    with sandbox.database(clone, "fixture", sandbox.env_for(clone)) as instance:
        sql, query, dump, _ = trial.session(clone, cp, db, *instance)
        clone_id, = query("SELECT @@server_uuid")
        require(clone_id != source_id and not query("SHOW TABLES"), "fresh clone")
        sql(recovered, db)
        require(audit(query, tables) == links, "FK drift")
        redump = dump()
        proof = trial.compare_sql(raw, redump, db, tables)
        require(min(proof["rows"].values()) > 0, "empty table")
        require(trial.table_hashes(redump, db, tables) == hashes, "row hash mismatch")
        require((restored / "private" / PENDING).read_bytes() == WAITING
                and (restored / "private" / NOTICE).read_bytes() == BODY, "attachment or pending bytes")
    return {**proof, "row_count": sum(proof["rows"].values()), "row_hashes": hashes, "files": expected,
            "snapshot_id": snapshot, "fk_columns": len(links), "jar_sha256": trial.JAR_SHA}


def main():
    require(os.name == "nt" and len(sys.argv) == 1, "Windows rehearsal takes no arguments")
    require(sandbox.sha(sandbox.RESTIC) == sandbox.RESTIC_SHA, "restic pin")
    require(shutil.disk_usage(trial.ROOT).free >= 2 * 1024**3, "insufficient fixture headroom")
    cp, schema = trial.compile_fixture()
    with tempfile.TemporaryDirectory(prefix="all-", dir=trial.BASE) as folder:
        base = Path(folder).resolve()
        require(base.parent == trial.BASE and base.name.startswith("all-"), "fixture target")
        proof = run(base, cp, schema)
        proof["sandbox_bytes"] = sum(p.stat().st_size for p in base.rglob("*") if p.is_file())
    require(not base.exists(), "fixture disposal")
    print("PASS ALL_TABLES_POPULATED_DISPOSED", json.dumps(proof, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
