"""Counterexamples for the WI043 source anchors. All changes are in memory."""
import csv
from pathlib import Path
import unittest
from unittest.mock import patch

import sales_held_workflows as workflows


class HeldWorkflowsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with Path(__file__).with_name('sales_held_operations.psv').open(encoding='utf8') as source:
            cls.rows = list(csv.DictReader(source, delimiter='|'))
        cls.matrix = workflows.read(workflows.PACK)

    def test_control_identity(self):
        for old, new, reason in (
            ('PasswordResetPage:159/111', 'PasswordResetPage:261/111', 'control owner 18'),
            ('PaymentOperationsPage:2053/', 'PaymentOperationsPage:2231/', 'payment control 4'),
            ('PaymentOperationsPage:2735/', 'PaymentOperationsPage:2749/', 'payment control 5'),
            ('MailCampaignsPage:267/', 'MailCampaignsPage:407/', 'shared control 23'),
            ('markUsed', 'markOther', 'service 19'),
        ):
            with self.subTest(old=old):
                self.assertIn(old, self.matrix)
                with self.assertRaisesRegex(SystemExit, reason):
                    workflows.verify(self.rows, self.matrix.replace(old, new))

    def test_mounted_page_and_guards(self):
        router = 'router/index.tsx'
        read = workflows.read
        for target, old, new, reason in (
            (router, '<PasswordResetPage />', '<LoginPage />', 'mounted page 18'),
            (router, "candidateGate(<SocialLoginPage />, 'signup')",
             "candidateGate(<SocialLoginPage />, 'payment')", 'candidate gate 20'),
            (router, 'adminOnly(<AdminLayout />)', 'authRequired(<AdminLayout />)', 'admin layout'),
            (router, 'businessOnly(<CompanyCertStatusPage />)',
             'authRequired(<CompanyCertStatusPage />)', 'route guard 30'),
            ('pages/admin/TrackManagePage.tsx', '<AudioProcessingStatus', '<Other', 'nested control 33'),
        ):
            with self.subTest(target=target, old=old):
                path = workflows.WEB / target
                original = read(path)
                self.assertIn(old, original)
                changed = original.replace(old, new)
                with patch.object(workflows, 'read', lambda p: changed if p == path else read(p)):
                    with self.assertRaisesRegex(SystemExit, reason):
                        workflows.verify(self.rows, self.matrix)


if __name__ == '__main__':
    unittest.main()
