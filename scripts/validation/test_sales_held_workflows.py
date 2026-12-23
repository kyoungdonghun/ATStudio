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
            ('UserSubscriptionCorrectionModal:1080/', 'UserSubscriptionCorrectionModal:1107/', 'shared control 11'),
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

    def test_original_matrix_and_current_sources_must_both_match(self):
        with self.assertRaisesRegex(SystemExit, 'expected WI043 coordinates for AuthController'):
            workflows.verify(self.rows, self.matrix.replace('AuthController:73', 'AuthController:72'))

        read = workflows.read
        for path, reason in (
            (workflows.WEB / 'pages/subscriber/SubscriptionManagePage.tsx', 'control 2'),
            (workflows.WEB / 'api/userSubscriptions.ts', 'HTTP 2'),
            (workflows.WEB / 'pages/admin/PaymentOperationsPage.tsx', 'control 4'),
            (workflows.WEB / 'api/admin.ts', 'HTTP 4'),
            (workflows.JAVA / 'service/AdminPaymentEntitlementCorrectionService.java', 'service 7'),
            (workflows.JAVA / 'service/AdminPaymentIncidentService.java', 'service 16'),
            (workflows.JAVA / 'controller/AuthController.java', 'controller 17'),
            (workflows.WEB / 'pages/admin/UserSubscriptionCorrectionModal.tsx', 'control 10'),
            (workflows.JAVA / 'service/AdminSubscriptionCorrectionService.java', 'service 10'),
            (workflows.WEB / 'pages/admin/MailCampaignsPage.tsx', 'control 23'),
            (workflows.JAVA / 'service/campaign/CampaignService.java', 'service 23'),
            (workflows.WEB / 'pages/creator/TrackUploadPage.tsx', 'control 32'),
            (workflows.JAVA / 'service/TrackService.java', 'service 32'),
        ):
            with self.subTest(path=path):
                shifted = '\n' + read(path)
                with patch.object(workflows, 'read', lambda p: shifted if p == path else read(p)):
                    with self.assertRaisesRegex(SystemExit, reason):
                        workflows.verify(self.rows, self.matrix)

    def test_same_page_wrong_action(self):
        read = workflows.read
        for file, old, wrong, reason in (
            ('subscriber/SubscriptionManagePage', 'onClick={() => void handleChangePlan()}',
             'onClick={() => setUpgradeConfirmation(null)}', 'shared control 2'),
            ('creator/TrackUploadPage', 'onSubmit={handleSubmit}', 'onSubmit={cancel}', 'shared control 32'),
        ):
            with self.subTest(file=file):
                path = workflows.WEB / 'pages' / (file + '.tsx')
                source = read(path)
                self.assertIn(old, source)
                changed = source.replace(old, wrong)
                with patch.object(workflows, 'read', lambda p: changed if p == path else read(p)):
                    with self.assertRaisesRegex(SystemExit, reason):
                        workflows.verify(self.rows, self.matrix)


if __name__ == '__main__':
    unittest.main()
