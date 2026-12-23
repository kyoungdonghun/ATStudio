"""WI-20261220-ATS-019. Local sales restore rejection controls, run from repo root."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sales_roundtrip as sales

lab = runpy.run_path('scripts/validation/synthetic-full-restore/windows_roundtrip.py')
from backup_protocol import GateError


class SalesFiles(unittest.TestCase):
    def setUp(self):
        self.media = {1: (b'wav1', b'mp31'), 2: (b'wav2', b'mp32')}
        self.tracks = '\n'.join(f'{i}\ttracks/audio/original{i}.wav\ttracks/audio/fixture{i}.mp3\t0\t1\t1'
                                for i in (1, 2))
        self.recordings = '\n'.join(f'{i}\t0\t{sha256(self.media[i][0]).hexdigest()}\tKRATS260000{i}'
                                    for i in (1, 2))

    def catalog(self, tracks, recordings):
        return sales.check_catalog(Mock(side_effect=[tracks, recordings]), self.media)

    def test_missing_reference_or_unreferenced_original(self):
        self.assertEqual(len(self.catalog(self.tracks, self.recordings)), 4)
        for old, replacement in [('original2.wav', 'missing.wav'), ('original2.wav', 'original1.wav'),
                                 ('fixture2.mp3', 'fixture1.mp3'), ('fixture1.mp3', '../outside'),
                                 ('\t0\t1\t1', '\t0\t1\t0')]:
            with self.subTest(replacement=replacement), self.assertRaisesRegex(RuntimeError, 'reference'):
                self.catalog(self.tracks.replace(old, replacement), self.recordings)

    def test_missing_extra_wrong_generation_or_mismatched_recording(self):
        one, two = self.recordings.splitlines()
        for rows in [one, self.recordings + '\n' + two, self.recordings.replace('2\t0\t', '2\t1\t'),
                     self.recordings.replace(sha256(b'wav2').hexdigest(), '0' * 64)]:
            with self.assertRaisesRegex(RuntimeError, 'reference'):
                self.catalog(self.tracks, rows)

    def test_orphan_same_count_swap_and_corruption_before_capture(self):
        files = self.catalog(self.tracks, self.recordings)
        with tempfile.TemporaryDirectory(prefix='ATS-019-files-') as folder:
            root = Path(folder).resolve()
            audio = root / 'tracks/audio'
            audio.mkdir(parents=True)
            for i, (wav, stream) in self.media.items():
                (audio / f'original{i}.wav').write_bytes(wav)
                (audio / f'fixture{i}.mp3').write_bytes(stream)
            sales.verify_files(lab, root, files)
            orphan, original = audio / 'orphan.wav', audio / 'original2.wav'
            orphan.write_bytes(b'wav2')
            with self.assertRaisesRegex(RuntimeError, 'manifest'):
                sales.verify_files(lab, root, files)
            original.unlink()
            with self.assertRaisesRegex(RuntimeError, 'manifest'):
                sales.verify_files(lab, root, files)
            orphan.rename(original)
            original.write_bytes(b'wav1')
            with self.assertRaisesRegex(RuntimeError, 'manifest'):
                sales.verify_files(lab, root, files)
        self.assertFalse(root.exists())


class SalesDatabase(unittest.TestCase):
    def test_incomplete_sql_even_when_well_formed(self):
        tables = sorted([*sales.POPULATION, 'empty_table'])
        ddl = [f'CREATE TABLE `{table}` (id INT);' for table in tables]
        inserts = [f'INSERT INTO `{table}` VALUES ({i});' for table, count in sales.POPULATION.items()
                   for i in range(1, count + 1)]
        self.assertEqual(len(inserts), 28)
        raw = ('\n'.join(ddl + inserts)).encode()
        sales.verify_dump(raw, tables)
        for row in inserts:
            with self.subTest(row=row), self.assertRaisesRegex(RuntimeError, 'incomplete sales dump'):
                sales.verify_dump(raw.replace(row.encode(), b''), tables)
        with self.assertRaisesRegex(GateError, 'RESTORE_TABLES'):
            sales.verify_dump(raw.replace(ddl[0].encode(), b''), tables)
        with self.assertRaisesRegex(GateError, 'RESTORE_SQL_BOUND'):
            sales.verify_dump(b'', tables)

    def test_ddl_charset_equivalence_is_limited_to_definition_tokens(self):
        clause = 'COLLATE utf8mb4_unicode_ci'
        explicit = 'CHARACTER SET utf8mb4 ' + clause

        def definition(charset, note):
            line = f"t\tCREATE TABLE `t` (\\n  `label` text {charset} COMMENT '{note}'\\n)"
            return sales.table_definitions(lambda _: line, ['t'])
        self.assertEqual(definition(clause, clause), definition(explicit, clause))
        self.assertNotEqual(definition(clause, clause), definition(explicit, explicit))
        self.assertNotEqual(definition(clause, clause), definition('COLLATE utf8mb4_bin', clause))

    def test_original_database_witness_rejects_same_count_substitution(self):
        tables = sorted([*sales.POPULATION, 'empty_table'])
        columns = '\n'.join(f'{name}\tid' for name in tables)
        ddl = '\n'.join(f'{name}\tCREATE TABLE `{name}` (id INT)' for name in tables)
        rows = [f'{table}\t{i:064x}' for table, count in sales.POPULATION.items() for i in range(count)]

        def query(values, schema=ddl):
            return Mock(side_effect=[columns, '\n'.join(values), schema])
        source = sales.database_state(query(rows), tables)
        sales.verify_database(query(reversed(rows)), tables, source)
        with self.assertRaisesRegex(RuntimeError, 'rows differ'):
            sales.verify_database(query([rows[1], *rows[1:]]), tables, source)
        with self.assertRaisesRegex(RuntimeError, 'fixture population'):
            sales.verify_database(query(rows[:-1]), tables, source)
        with self.assertRaisesRegex(RuntimeError, 'schema differs'):
            sales.verify_database(query(rows, ddl.replace('(id INT)', '(id BIGINT)', 1)), tables, source)


if __name__ == '__main__':
    unittest.main()
