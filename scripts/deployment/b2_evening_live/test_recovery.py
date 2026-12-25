"""Offline base plus December 23 quarantine. Windows restic, synthetic files and in-memory objects."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import continue_server as extension
from server_test import SCRATCH, Storage, TICKET, entry, fixture, recovery, w


class CombinedStorage(Storage):
    def put_object(self, **kwargs):
        if kwargs['Key'].startswith(w.local.PREFIX):
            return fixture.Fake.put_object(self, **kwargs)
        return super().put_object(**kwargs)


class CombinedRecovery(unittest.TestCase):
    def test_quarantine(self):
        SCRATCH.mkdir(exist_ok=True, parents=True)
        with tempfile.TemporaryDirectory(dir=SCRATCH) as temp:
            root = Path(temp)
            roots, password = fixture.fixture.inputs(root)
            api = CombinedStorage()

            def store(label):
                return fixture.store(fixture.fixture.session(root/label, password), api)

            seed = store('seed')
            catalog, _, audit = w.p.catalog(roots, seed.ctx.tick)
            base = {k[6:]: v for k, v in catalog.items() if k.startswith('media/') and v is not None}
            pins = []
            initial, _ = seed.publish(roots, audit, w.storelib.baseline(api.rows, seed.rid),
                                      lambda pin: pins.append(pin) is None)
            anchor, = pins
            original = (roots['authority']/'exclusions.v1').read_bytes()
            event = 'b'*64
            head = w.sha((audit['seal']+':'+event).encode())
            ledger = original + (event+' '+head+'\n').encode()
            # Token-model fixture only. Keep the control row consistent with its three-column DDL.
            columns = {'b2_trial_control': 'id int, closed_at datetime, erasure_head char(64)'}
            sql = ''.join(f'CREATE TABLE `{table}` ({columns.get(table, "id int")});\n'
                          for table in sorted(w.p.TABLES))
            sql += f"INSERT INTO `b2_trial_control` VALUES (1,NULL,'{head}');\n"
            paths = {'database.sql': sql.encode(), 'exclusions.v1': ledger}
            rows = base.copy()
            del rows['private/sample.wav']
            day = extension.DAY
            writer = store('day')
            old = writer.rows()
            writer.protect(old)
            (root/'days'/day).mkdir(parents=True)
            with patch.object(w, 'DAYS', extension.DAYS), patch.object(w, 'STATE', root), \
                    patch.object(w, 'ledger_cfg', return_value={}), \
                    patch.object(w.backup, 'read_ledger', return_value=ledger):
                meta = w.metadata(day, anchor, w.sha(ledger), base, rows,
                                  {k: entry(v) for k, v in paths.items()})
                proof = w.pack(writer.ctx, meta, paths)
                point, size, _ = w.publish(writer, proof, base, old, ledger, ['a'*64, 'b'*64], TICKET, day)
                receipt = dict(day=day, policy=w.POLICY, kind='receipt', ticket=TICKET,
                               outcome='OK', point=point, bytes=size, head=w.sha(ledger))
                output = root/'quarantine'
                first, second = store('first'), store('second')
                writes = api.calls.copy()
                with self.assertRaisesRegex(w.p.Hold, 'REPOSITORY'):
                    recovery.quarantine(first, first, initial, anchor, receipt, output)
                with self.assertRaisesRegex(w.p.Hold, 'INDEPENDENT_RECEIPT'):
                    recovery.quarantine(first, second, initial, '0'*64, receipt, output)
                self.assertFalse(output.exists())
                result = recovery.quarantine(first, second, initial, anchor, receipt, output)
                self.assertEqual(result, dict(stage='QUARANTINE_ONLY', entries=len(rows)+2, tables=52))
                self.assertEqual(api.calls, writes)
                self.assertEqual((output/'exclusions.v1').read_bytes(), ledger)
                self.assertFalse((output/'media/private/sample.wav').exists())
                self.assertTrue((roots['media/private']/'sample.wav').exists())
                model = w.backup.restore.sql_model((output/'database.sql').read_bytes(), w.SCHEMA,
                                                   sorted(w.p.TABLES))
                w.backup.verify_dump_erasure({}, model)
                with patch.object(w.backup, 'read_ledger', return_value=original):
                    with self.assertRaisesRegex(w.backup.protocol.GateError, 'B2_DUMP_ERASURE_OR_PENDING'):
                        w.backup.verify_dump_erasure({}, model)


if __name__ == '__main__':
    unittest.main()
