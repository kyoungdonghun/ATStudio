"""In-memory negative controls for the offline pair comparison."""
import unittest
from io import BytesIO
from zipfile import ZipFile

import sales_pair_check as pair


class PairTest(unittest.TestCase):
    classes = {'a.class': b'compiled'}
    resources = {'pricing-routes.txt': b'routes', 'schema.sql': b'sql',
                 'atstudio-sales-release-id': b'id'}

    def check(self, entries, *, classes=None, duplicate=False):
        buf = BytesIO()
        with ZipFile(buf, 'w') as jar:
            jar.writestr('META-INF/MANIFEST.MF', 'Start-Class: com.atstudio.atstudio.config.SalesRelease')
            for name, data in entries.items():
                jar.writestr(pair.PREFIX + name, data)
            if duplicate:
                with self.assertWarns(UserWarning):
                    jar.writestr(pair.PREFIX + 'a.class', b'compiled')
        pair.check_archive(buf.getvalue(), self.classes if classes is None else classes, self.resources)

    def test_matching(self):
        self.check(self.classes | self.resources)

    def test_duplicate_jar_entries(self):
        with self.assertRaisesRegex(ValueError, 'duplicate JAR entries'):
            self.check(self.classes | self.resources, duplicate=True)

    def test_missing_or_empty_reference_classes(self):
        with self.assertRaisesRegex(ValueError, 'no compiled classes in build/sales-journey18-java/classes/java/main'):
            self.check(self.classes | self.resources, classes={})

    def test_missing_changed_extra(self):
        original = self.classes | self.resources
        for name in original:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'changed=\\[' + repr(name)):
                self.check(original | {name: b'stale'})
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'missing=\\[' + repr(name)):
                self.check({k: v for k, v in original.items() if k != name})
        for name in ('extra.class', 'extra.sql', 'journey-routes.txt'):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'extra=\\[' + repr(name)):
                self.check(original | {name: b'extra'})

    def test_pins(self):
        for field in ('web', 'jar', 'manifest', 'sql'):
            pair.verify({field: 'digest'}, {field: 'digest'})
            with self.assertRaises(ValueError):
                pair.verify({field: 'digest'}, {field: 'stale'})

    def test_same_count_wrong_route(self):
        old = [f'GET /api/{i}' for i in range(130)]
        held = [f'GET /api/h{i}' for i in range(39)]
        text = '\n'.join(f'| `{path}` | yes | {code} |' for code, group in
                         [('I', old), ('H', held + sorted(pair.ADDED))] for path in group)
        self.assertEqual(pair.inventory(text, old + sorted(pair.ADDED))['held'], 39)
        with self.assertRaises(ValueError):
            pair.inventory(text, old + held[:2])

