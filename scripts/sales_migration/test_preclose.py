"""Run with python -B -m unittest -v scripts.sales_migration.test_preclose."""
import unittest
from unittest.mock import patch

from . import check_closure as c, project as p, rehearse as r


class PreClose(unittest.TestCase):
    def test_unchanged_on_hold(self):
        with r.isolated() as (sql, root, port):
            files = c.seed_open_source(sql, root)
            c.preclose(sql, root, files)
            tables = [f"{db}.{t}" for db in (p.SOURCE, p.TARGET, p.CONTROL) for t in p.inventory(sql, db)]
            self.assertEqual(len(tables), 115)

            def snapshot(change=""):
                # Include every table, the independent ledger, and all source files,
                # even files that have no catalog reference.
                rows = sql(f"""USE {p.SOURCE}; {change}
                    CHECKSUM TABLE {','.join(tables)} EXTENDED;
                    SET SESSION information_schema_stats_expiry=0;
                    SELECT table_schema,table_name,auto_increment FROM information_schema.tables
                      WHERE table_schema IN ('{p.SOURCE}','{p.TARGET}') AND auto_increment IS NOT NULL
                      ORDER BY 1,2;""")
                self.assertNotIn("\tNULL", rows)
                self.assertGreater(len(rows.splitlines()), len(tables))
                self.assertEqual((root/"independent.log").read_bytes(), c.HEADER)
                for name in ("preclose.sql", "fixture-input", "verified-head", "reserved", "receipt", "public", "private"):
                    self.assertFalse((root/name).exists())
                return rows, {f.relative_to(root): p.file_hash(f) for f in (root/"source").rglob("*") if f.is_file()}

            def hold(change, reason="pre-close reconciliation"):
                before = snapshot(change + ";")
                with self.assertRaisesRegex(ValueError, reason):
                    c.close(sql, root, port, files)
                self.assertEqual(snapshot(), before)

            # Restore only the intentional mutation in this disposable fixture.
            # Neither Java nor a provider may be reached on refusal.
            for table, field, invalid, valid in [
                ("payment_orders", "confirmed_at", "NULL", "'2025-01-01'"),
                ("payment_orders", "pg_transaction_id", "NULL", "'txn-7'"),
                ("payment_orders", "order_id", "CHAR(9)", "'order-7'"),
                ("payment_orders", "billing_agreement_id", "NULL", "7"),
                ("payment_orders", "user_subscription_id", "NULL", "7"),
                ("payment_orders", "status", "'PENDING_PROVIDER_CONFIRMATION'", "'DONE'"),
                ("payment_orders", "processing_started_at", "NOW()", "NULL"),
                ("payment_orders", "currency", "'USD'", "'KRW'"),
                ("payment_orders", "failure_message", "'contradiction'", "NULL"),
                ("subscription_payments", "pg_transaction_id", "'TXN-7'", "'txn-7'"),
                ("subscription_payments", "pg_transaction_id", "'txn-7 '", "'txn-7'"),
                ("subscription_payments", "pg_transaction_id", "NULL", "'txn-7'"),
                ("subscription_payments", "user_id", "1", "7"),
                ("subscription_payments", "subscription_id", "2", "1"),
                ("subscription_payments", "billing_cycle", "'YEARLY'", "'MONTHLY'"),
                ("subscription_payments", "amount", "101", "100"),
                ("subscription_payments", "payment_order_id", "NULL", "7"),
                ("subscription_payments", "payment_status", "'READY'", "'DONE'"),
                ("subscription_payments", "payment_status", "'REFUND'", "'DONE'"),
                ("billing_agreements", "billing_key_ciphertext", "'residual'", "NULL"),
                ("billing_agreements", "billing_key_fingerprint", "'residual'", "NULL"),
                ("billing_agreements", "billing_key_cleanup_status", "'REQUIRED'", "'NONE'"),
                ("billing_agreements", "renewal_retry_at", "CURDATE()", "NULL"),
                ("user_subscriptions", "status", "'ACTIVE'", "'EXPIRED'"),
                ("user_subscriptions", "pending_subscription_id", "2", "NULL"),
            ]:
                with self.subTest(table=table, field=field, invalid=invalid):
                    update = f"UPDATE {table} SET {field}="
                    hold(update + invalid + " WHERE id=7")
                    sql(f"USE {p.SOURCE}; {update}{valid} WHERE id=7")
            for field in ("billing_agreement_id", "user_subscription_id"):
                with self.subTest(foreign_owner=field):
                    change = ";".join(f"UPDATE {t} SET {field}={{}} WHERE id=7"
                                      for t in ("payment_orders", "subscription_payments"))
                    hold(change.replace("{}", "1"))
                    sql(f"USE {p.SOURCE}; " + change.replace("{}", "7"))
            for field, invalid, valid in [
                ("confirmed_at", "NULL", "'2025-01-01'"),
                ("user_subscription_id", "NULL", "7"),
                ("pg_transaction_id", "'billing-agreement-Mandate'", "'billing-agreement-mandate'"),
            ]:
                with self.subTest(mandate=field):
                    update = f"UPDATE payment_orders SET {field}={{}} WHERE order_id='mandate'"
                    hold(update.format(invalid))
                    sql(f"USE {p.SOURCE}; " + update.format(valid))
            pair = ";".join(f"UPDATE {t} SET amount={{}} WHERE id=7"
                            for t in ("payment_orders", "subscription_payments"))
            hold(pair.replace("{}", "101"))
            sql(f"USE {p.SOURCE}; " + pair.replace("{}", "100"))
            sql(f"UPDATE {p.SOURCE}.billing_agreements SET next_billing_at='2025-02-01' WHERE id=7")
            c.preclose(sql, root, files)
            hold(f"INSERT INTO {p.TARGET}.tags(name,type) VALUES('occupied','GENRE')", "target not fresh")
            sql(f"DELETE FROM {p.TARGET}.tags WHERE name='occupied'")
            hold("INSERT INTO questions(user_id,title,content,category) VALUES(7,'hold','test','PRIVACY_DELETION')")
            sql(f"DELETE FROM {p.SOURCE}.questions WHERE title='hold'")
            hold("""INSERT INTO payment_settlements(source,provider,status,deduplication_key,import_batch_key,
                     order_id,user_id,gross_amount,net_settlement_amount,settlement_base_date)
                     VALUES('CSV_MANUAL','TOSS','MISMATCHED','test','batch','order-7',7,100,80,'2025-01-02')""")
            hold("UPDATE payment_settlements SET status='MATCHED'")
            self.assertEqual(sql(f"SELECT COUNT(*) FROM {p.CONTROL}.launch"), "0")

    def test_copy_contract(self):
        src = ["users", "subscriptions", "tags", "tracks", "notices", "track_tags",
               "likes", "notice_attachments", "albums", "album_tracks", "album_likes", "site_settings"]
        self.assertEqual(set(p.COPY), set(src))
        base = src + ["b2_trial_control"] + [t for t in p.EXCLUDED if not t.startswith("sales_")]
        dst = src + ["b2_trial_control", "sales_recording"] + list(p.EXCLUDED)
        p.check_tables(base, dst)
        with patch.object(p, "COPY", (*src[:-1], "user_consents")), self.assertRaisesRegex(ValueError, "coverage"):
            p.check_tables(base, dst)

    def test_retained_refund_change_before_projection(self):
        with r.isolated() as (sql, root, _):
            files = c.seed_open_source(sql, root)
            before = c.preserved_source(sql)
            sql(f"""UPDATE {p.SOURCE}.subscription_payments
                    SET payment_status='DONE',updated_at=updated_at WHERE user_id=1""")
            self.assertEqual(sql(f"USE {p.SOURCE}; {p.pending_query()}"), "0")
            with self.assertRaisesRegex(ValueError, "closure changed retained records"):
                c.project_closed(sql, root, files, p.ZERO, before)
            self.assertEqual(sql(f"SELECT COUNT(*) FROM {p.CONTROL}.launch"), "0")
            self.assertFalse((root/"reserved").exists())
            self.assertFalse((root/"receipt").exists())

    def test_exclusion_before_commit(self):
        with r.isolated() as (sql, root, _):
            proof = r.setup(sql, root, "non-login")

            def contaminate(statement):
                if "START TRANSACTION;" in statement:
                    marker = "INSERT INTO checks SELECT (SELECT COUNT(*)=0 FROM "
                    self.assertEqual(statement.count(marker), 48)
                    statement = statement.replace(marker, """
                        INSERT INTO email_verification_tokens SELECT * FROM ats11b_closed.email_verification_tokens;
                    """ + marker, 1)
                return sql(statement)

            with self.assertRaisesRegex(RuntimeError, "3819"):
                p.transfer(contaminate, root, proof)
            self.assertEqual(sql(f"SELECT COUNT(*) FROM {p.CONTROL}.launch"), "0")
            self.assertEqual(sql(f"SELECT COUNT(*) FROM {p.TARGET}.email_verification_tokens"), "0")
            self.assertEqual(sql(f"SELECT COUNT(*) FROM {p.TARGET}.users"), "0")
            self.assertTrue((root/"reserved").exists())
            self.assertFalse((root/"receipt").exists())

    def test_exclusion_on_readback(self):
        self.assert_committed_hold("UPDATE sales_recording SET isrc=LOWER(isrc)")

    def test_copy_on_readback(self):
        self.assert_committed_hold("UPDATE tracks SET title=LOWER(title),updated_at=updated_at")

    def test_counter_on_readback(self):
        self.assert_committed_hold("UPDATE tracks SET play_count=999,updated_at=updated_at")

    def test_launch_on_readback(self):
        self.assert_committed_hold(f"UPDATE {p.CONTROL}.launch SET server_uuid=UUID()")

    def assert_committed_hold(self, change):
        with r.isolated() as (sql, root, _):
            proof = r.setup(sql, root, "non-login")

            def contaminate(statement):
                result = sql(statement)
                if "START TRANSACTION;" in statement:
                    sql(f"USE {p.TARGET}; {change}")
                return result

            with self.assertRaisesRegex(ValueError, "projection readback"):
                p.transfer(contaminate, root, proof)
            self.assertEqual(sql(f"SELECT COUNT(*) FROM {p.CONTROL}.launch"), "1")
            self.assertTrue((root/"reserved").exists())
            self.assertFalse((root/"receipt").exists())
            with self.assertRaisesRegex(ValueError, "already claimed"):
                p.transfer(sql, root, proof)
