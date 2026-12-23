"""Negative paths and transaction boundaries on fresh synthetic MySQL only."""
import unittest
import subprocess

from rehearse import FFMPEG, isolated, setup, p


class Rehearsal(unittest.TestCase):
    def test_payment_finalization(self):
        with isolated() as (sql, root, _):
            proof = setup(sql, root, "non-login")
            tables = p.inventory(sql, p.SOURCE)

            def source(statement):
                sql(f"USE {p.SOURCE}; {statement}")

            def review():
                proof.update(source=p.contents(sql, p.SOURCE, tables),
                             generators=p.generators(sql, p.SOURCE))

            def reject(change):
                source(change)
                review()
                with self.subTest(change=change):
                    with self.assertRaisesRegex(ValueError, "source pending"):
                        p.transfer(sql, root, proof)
                    for name in ("reserved", "receipt", "public", "private"):
                        self.assertFalse((root / name).exists())
                    self.assertEqual(sql(f"SELECT COUNT(*) FROM {p.CONTROL}.launch"), "0")

            source("""INSERT INTO billing_agreements(user_id,provider,status,provider_customer_key)
                      VALUES(1,'TOSS','CANCELLED','local')""")
            reject("UPDATE billing_agreements SET billing_key_fingerprint=REPEAT('a',64)")
            reject("UPDATE billing_agreements SET billing_key_fingerprint=NULL,billing_key_cleanup_started_at=NOW()")
            source("""UPDATE billing_agreements SET billing_key_cleanup_started_at=NULL;
                INSERT INTO user_subscriptions(user_id,subscription_id,billing_cycle,status,started_at,expires_at)
                  VALUES(1,1,'MONTHLY','EXPIRED','2025-01-01','2025-02-01');
                INSERT INTO payment_orders(order_id,user_id,purpose,provider,status,subscription_id,
                    user_subscription_id,billing_agreement_id,billing_cycle,amount,expires_at)
                  VALUES('local',1,'SUBSCRIBE','TOSS','FAILED',1,1,1,'MONTHLY',100,NOW())""")
            reject("UPDATE payment_orders SET processing_started_at=NOW()")
            reject("UPDATE payment_orders SET processing_started_at=NULL,confirmed_at=NOW()")
            reject("UPDATE payment_orders SET confirmed_at=NULL,pg_transaction_id='local'")
            reject("UPDATE payment_orders SET status='DONE',confirmed_at=NOW()")
            reject("""UPDATE payment_orders SET status='FAILED',pg_transaction_id=NULL,confirmed_at=NULL;
                      INSERT INTO subscription_payments(user_id,user_subscription_id,subscription_id,
                       billing_agreement_id,billing_cycle,provider,amount,payment_status,pg_transaction_id)
                      VALUES(1,1,1,1,'MONTHLY','TOSS',100,'DONE','local')""")
            reject("""UPDATE payment_orders SET status='DONE',pg_transaction_id='local',confirmed_at=NOW();
                      UPDATE subscription_payments SET payment_order_id=1,amount=99""")
            reject("UPDATE subscription_payments SET amount=100,pg_transaction_id=NULL")
            reject("UPDATE subscription_payments SET pg_transaction_id='LOCAL'")
            reject("UPDATE subscription_payments SET pg_transaction_id='local '")
            reject("""UPDATE subscription_payments SET pg_transaction_id='local';
                      UPDATE payment_orders SET pg_transaction_id=NULL""")
            reject("UPDATE subscription_payments SET pg_transaction_id=NULL")
            reject("""UPDATE subscription_payments SET pg_transaction_id=CHAR(9);
                      UPDATE payment_orders SET pg_transaction_id=CHAR(9)""")
            reject("""UPDATE subscription_payments SET pg_transaction_id='local';
                      UPDATE payment_orders SET pg_transaction_id='local',confirmed_at=NULL""")
            reject("UPDATE payment_orders SET confirmed_at=NOW(),user_subscription_id=NULL")
            reject("UPDATE payment_orders SET user_subscription_id=1,billing_agreement_id=NULL")
            source("UPDATE payment_orders SET billing_agreement_id=1")
            reject("UPDATE subscription_payments SET pg_transaction_id='local',billing_agreement_id=NULL")
            reject("""UPDATE subscription_payments SET billing_agreement_id=1;
                      UPDATE payment_orders SET status='FAILED',pg_transaction_id=NULL,confirmed_at=NULL""")
            reject("""UPDATE payment_orders SET status='DONE',pg_transaction_id='local',confirmed_at=NOW();
                      UPDATE subscription_payments SET payment_status='READY'""")
            reject("""UPDATE subscription_payments SET payment_status='DONE';
                      UPDATE payment_orders SET purpose='BILLING_AGREEMENT'""")
            reject("""UPDATE payment_orders SET amount=0;
                      UPDATE subscription_payments SET amount=0""")
            reject("UPDATE payment_orders SET purpose='SUBSCRIBE'")

            # A zero-value registration still has a confirmation, local reference
            # and subscription. It is exempt only from a payment row.
            source("""UPDATE payment_orders SET amount=100;
                UPDATE subscription_payments SET amount=100,payment_status='REFUND';
                INSERT INTO payment_orders(order_id,user_id,purpose,provider,status,subscription_id,
                    billing_agreement_id,billing_cycle,amount,expires_at)
                  VALUES('mandate',1,'BILLING_AGREEMENT','TOSS','DONE',1,1,'MONTHLY',0,NOW())""")
            reject("UPDATE payment_orders SET confirmed_at=NOW() WHERE order_id='mandate'")
            reject("UPDATE payment_orders SET user_subscription_id=1 WHERE order_id='mandate'")
            reject("UPDATE payment_orders SET pg_transaction_id='billing-agreement-MANDATE' WHERE order_id='mandate'")
            reject("""UPDATE payment_orders SET pg_transaction_id='billing-agreement-mandate',confirmed_at=NULL
                      WHERE order_id='mandate'""")
            reject("""UPDATE payment_orders SET confirmed_at=NOW() WHERE order_id='mandate';
                      UPDATE payment_orders SET currency='USD' WHERE id=1""")
            reject("UPDATE payment_orders SET currency='KRW',failure_code='contradiction' WHERE id=1")
            reject("""UPDATE payment_orders SET failure_code=NULL;
                      UPDATE user_subscriptions SET pending_subscription_id=2""")
            reject("""UPDATE user_subscriptions SET pending_subscription_id=NULL;
                      UPDATE billing_agreements SET renewal_retry_at=CURDATE()""")
            # BillingAgreement.cancel can leave the scheduled date behind.
            source("UPDATE billing_agreements SET renewal_retry_at=NULL,next_billing_at='2025-02-01'")
            review()
            p.transfer(sql, root, proof)
            self.assertTrue((root / "receipt").exists())
            self.assertEqual(sql(f"SELECT COUNT(*) FROM {p.TARGET}.payment_orders"), "0")

    def test_restricted_playback_preconditions(self):
        with isolated() as (sql,root,_):
            proof = setup(sql,root,"non-login")
            audio = root/"source/public/tracks/audio"
            stream = audio/"stream.mp3"
            playable = stream.read_bytes()
            def reject(reason):
                # Review the modified snapshot too. Refusal must come from the stream rule.
                proof.update(source=p.contents(sql,p.SOURCE,p.inventory(sql,p.SOURCE)),
                             files=p.manifest(sql,root/"source"),generators=p.generators(sql,p.SOURCE))
                with self.subTest(reason=reason),self.assertRaisesRegex(ValueError,reason):
                    p.transfer(sql,root,proof)
                self.assertFalse((root/"reserved").exists())
                self.assertFalse((root/"receipt").exists())
                self.assertEqual(sql(f"SELECT COUNT(*) FROM {p.CONTROL}.launch"),"0")

            sql(f"UPDATE {p.SOURCE}.tracks SET is_active=0 WHERE id=1")
            proof["active"]=[]
            reject("linked track inactive")
            proof["active"]=["1"]
            sql(f"UPDATE {p.SOURCE}.tracks SET is_active=1,stream_required=0,stream_audio_file=NULL WHERE id=1")
            stream.unlink()
            reject("missing or unsupported stream")
            sql(f"UPDATE {p.SOURCE}.tracks SET stream_audio_file='tracks/audio/stream.aac' WHERE id=1")
            wrong = audio/"stream.aac"
            wrong.write_bytes(playable)
            reject("missing or unsupported stream")
            wrong.unlink()
            sql(f"UPDATE {p.SOURCE}.tracks SET stream_audio_file='tracks/audio/stream.mp3' WHERE id=1")
            stream.write_bytes(b"not audio")
            reject("invalid stream content")
            stream.write_bytes((audio/"source.wav").read_bytes())
            reject("original in stream")
            stream.write_bytes(playable)
            (audio/"other.mp3").write_bytes(playable)
            sql(f"INSERT INTO {p.SOURCE}.tracks(title,bpm,tonality,audio_file,user_id,is_active) "
                "VALUES('Inactive',100,'C','tracks/audio/other.mp3',1,0)")
            proof["recordings"]["2"]=("0",p.file_hash(stream),"ZZAAA2600002")
            reject("original in stream")

    def test_drift_and_success(self):
        with isolated() as (sql, root, _):
            proof = setup(sql,root,"non-login")
            gen, digest, code = proof["recordings"]["1"]
            for changes, reason in [
                (dict(instance="another"),"instance mismatch"),
                (dict(head=p.ZERO),"closure"),
                (dict(retired=False),"external disposition"),
                (dict(reconciled=False),"external disposition"),
                (dict(admins=[]),"roster"),
                (dict(active=[]),"visibility"),
                (dict(source="changed"),"review drift"),
                (dict(files={}),"file drift"),
                (dict(linked=["1","999"]),"recording list"),
                (dict(listen_only=["999"]),"recording list"),
                (dict(linked=["1","1"]),"recording list"),
                (dict(control_schema="changed"),"DDL mismatch"),
                (dict(recordings={}),"coverage"),
                (dict(recordings={"1":("1",digest,code)}),"recording mismatch"),
                (dict(recordings={"1":(gen,p.ZERO,code)}),"recording mismatch"),
                (dict(recordings={"1":(gen,digest,None)}),"linked recording missing"),
                (dict(recordings={"1":(gen,digest,"invalid")}),"recording"),
                (dict(generators=""),"high water"),
                (dict(target_schema="changed"),"DDL mismatch")
            ]:
                with self.subTest(case=reason),self.assertRaisesRegex(ValueError,reason):
                    p.transfer(sql,root,proof|changes)
            sql(f"INSERT INTO {p.SOURCE}.b2_trial_file_cleanup VALUES('PRIVATE','pending')")
            with self.assertRaisesRegex(ValueError,"source pending"):
                p.transfer(sql,root,proof)
            sql(f"DELETE FROM {p.SOURCE}.b2_trial_file_cleanup WHERE file_key='pending'")
            sql(f"INSERT INTO {p.SOURCE}.billing_agreements(user_id,provider,provider_customer_key,status) "
                "VALUES(1,'TOSS','fixture','ACTIVE')")
            with self.assertRaisesRegex(ValueError,"source pending"):
                p.transfer(sql,root,proof)
            sql(f"DELETE FROM {p.SOURCE}.billing_agreements WHERE user_id=1")
            sql(f"CREATE TRIGGER {p.TARGET}.bump AFTER UPDATE ON {p.TARGET}.tracks FOR EACH ROW "
                f"INSERT INTO {p.TARGET}.tags(name,type) VALUES('extra','MOOD')")
            with self.assertRaisesRegex(ValueError,"unexpected schema objects"):
                p.transfer(sql,root,proof)
            sql(f"DROP TRIGGER {p.TARGET}.bump")
            sql(f"INSERT INTO {p.SOURCE}.users(id,email,nickname) VALUES(937,'removed@example.invalid','removed');"
                f"DELETE FROM {p.SOURCE}.users WHERE id=937")
            with self.assertRaisesRegex(ValueError,"high water"):
                p.transfer(sql,root,proof)
            proof["generators"]=p.generators(sql,p.SOURCE)
            self.assertIn("users\t938",proof["generators"].splitlines())
            path=root/"source/public/tracks/audio/source.wav"
            extra=path.with_name("orphan.mp3")
            extra.write_bytes(b"orphan")
            with self.assertRaisesRegex(ValueError,"unreviewed"):
                p.manifest(sql,root/"source")
            extra.unlink()
            with self.assertRaisesRegex(ValueError,"case alias"):
                p.manifest(lambda _: "public\ttracks/audio/\ttracks/audio/source.wav\n"
                                     "public\ttracks/audio/\ttracks/audio/SOURCE.wav",root/"source")
            old=path.read_bytes()
            path.write_bytes(b'x'*len(old))
            with self.assertRaisesRegex(ValueError,"file drift"):
                p.transfer(sql,root,proof)
            path.write_bytes(old)
            digest=p.transfer(sql,root,proof)
            def target(query):
                return sql(f"USE {p.TARGET}; "+query)
            self.assertEqual(target("SELECT play_count,download_count,like_count,is_active FROM tracks"),"0\t0\t1\t1")
            self.assertEqual(target("SELECT like_count FROM albums"),"1")
            self.assertEqual(target("SELECT COUNT(*) FROM email_verification_tokens"),"0")
            self.assertEqual(target("SELECT isrc FROM sales_recording"),code)
            self.assertEqual(target("SELECT refresh_token FROM users"),"NULL")
            self.assertIn("users\t938",p.generators(sql,p.TARGET).splitlines())
            target("INSERT INTO users(email,nickname) VALUES('fresh@example.invalid','fresh')")
            self.assertEqual(target("SELECT id FROM users WHERE nickname='fresh'"),"938")
            for key in ("source.wav","stream.mp3"):
                subprocess.run([str(FFMPEG),"-nostdin","-v","error","-xerror","-i",
                                root/"public/tracks/audio"/key,"-f","null","-"],check=True,timeout=15)
            self.assertEqual(sql(f"SELECT play_count,download_count FROM {p.SOURCE}.tracks"),"77\t88")
            target("UPDATE tracks SET play_count=77,download_count=88 WHERE id=1")
            p.verify_launch(sql,root,digest)
            with self.assertRaisesRegex(ValueError,"already claimed"):
                p.transfer(sql,root,proof)
            self.assertEqual(target("SELECT play_count FROM tracks"),"77")
            sql(f"UPDATE {p.CONTROL}.launch SET server_uuid=UUID()")
            with self.assertRaisesRegex(ValueError,"receipt disagreement"):
                p.verify_launch(sql,root,digest)
            sql(f"UPDATE {p.CONTROL}.launch SET server_uuid=@@server_uuid")
            p.verify_launch(sql,root,digest)
            (root/"receipt").write_bytes(p.ZERO.encode())
            with self.assertRaisesRegex(ValueError,"receipt disagreement"):
                p.verify_launch(sql,root,digest)

    def test_rollback(self):
        with isolated() as (sql,root,_):
            proof=setup(sql,root,"non-login")
            with self.assertRaisesRegex(RuntimeError,"3819"):
                p.transfer(sql,root,proof,"rollback")
            self.assertEqual(sql(f"SELECT COUNT(*) FROM {p.TARGET}.tracks"),"0")
            self.assertEqual(sql(f"SELECT COUNT(*) FROM {p.CONTROL}.launch"),"0")
            with self.assertRaisesRegex(ValueError,"already claimed"):
                p.transfer(sql,root,proof)

    def test_stale_closure(self):
        with isolated() as (sql,root,_):
            proof=setup(sql,root,"non-login")
            def change_before_transaction(q):
                if "START TRANSACTION;" in q:
                    sql(f"UPDATE {p.SOURCE}.b2_trial_control SET erasure_head=REPEAT('b',64)")
                return sql(q)
            with self.assertRaisesRegex(RuntimeError,"3819"):
                p.transfer(change_before_transaction,root,proof)
            self.assertFalse((root/"receipt").exists())
            self.assertEqual(sql(f"SELECT COUNT(*) FROM {p.TARGET}.tracks"),"0")
            self.assertEqual(sql(f"SELECT COUNT(*) FROM {p.CONTROL}.launch"),"0")

    def test_after_commit_listen_only(self):
        with isolated() as (sql,root,_):
            proof=setup(sql,root,"non-login")
            gen,digest,_=proof["recordings"]["1"]
            proof.update(linked=[],listen_only=["1"],recordings={"1":(gen,digest,None)})
            with self.assertRaisesRegex(ValueError,"external receipt interrupted"):
                p.transfer(sql,root,proof,"after_commit")
            self.assertFalse((root/"receipt").exists())
            self.assertEqual(sql(f"SELECT COUNT(*) FROM {p.CONTROL}.launch"),"1")
            self.assertEqual(sql(f"SELECT is_active FROM {p.TARGET}.tracks"),"1")
            self.assertEqual(sql(f"SELECT COUNT(*) FROM {p.TARGET}.sales_recording"),"0")
            with self.assertRaisesRegex(ValueError,"already claimed"):
                p.transfer(sql,root,proof)


if __name__=="__main__":
    unittest.main()
