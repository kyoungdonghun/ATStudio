"""Local negative checks, no host services or credentials."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location('restart', Path(__file__).with_name('restart.py'))
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)


class Restart(unittest.TestCase):
    def test_candidate(self):
        for name, path in r.TARGET.items():
            text = r.FILES[path]
            self.assertIn(b'RestartMode=direct\n', text)
            self.assertIn(b'Restart=on-failure\n', text)
            self.assertEqual(name == r.APP, b'RestartPreventExitStatus=78\n' in text)

    def test_reload_only(self):
        import ast
        tree = ast.parse(Path(r.__file__).read_text())
        calls = {node.args[0].value for node in ast.walk(tree) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name) and node.func.id == 'ctl'}
        self.assertEqual(calls, {'--version', 'show', 'daemon-reload'})

    def test_pending_reload(self):
        with patch.object(r, 'ctl', return_value='no\nyes\nno'), self.assertRaisesRegex(RuntimeError, 'PENDING'):
            r.clean_manager()

    def test_backup_history(self):
        timer = dict(FragmentPath=str(r.SYSTEM/r.TIMER), DropInPaths='', ActiveState='active',
                     SubState='waiting', UnitFileState='enabled', Persistent='no', InvocationID='1'*32,
                     NextElapseUSecRealtime='Sat 2026-12-19 23:00:00 KST')
        worker = dict(FragmentPath=str(r.SYSTEM/r.WORKER), DropInPaths='', ActiveState='failed',
                      SubState='failed', MainPID='0', ControlPID='0', RefuseManualStart='yes',
                      Result='exit-code', ExecMainStatus='78', ExecMainExitTimestamp='Fri 2026-12-18 23:00:00 KST')
        with patch.object(r, 'show', side_effect=lambda n, _: timer if n == r.TIMER else worker), \
                patch.object(r, 'read', return_value=b'unit'):
            self.assertEqual(r.backup()[1], worker)
            for key, value in [('ControlPID', '45'), ('ExecMainStatus', '77'),
                               ('ExecMainExitTimestamp', 'Sat 2026-12-19 23:00:00 KST')]:
                with patch.dict(worker, {key:value}), self.assertRaisesRegex(RuntimeError, 'WORKER'):
                    r.backup()

    def test_service(self):
        for name in r.BASE:
            fields = dict(ActiveState='active', SubState='running', MainPID='1234', NRestarts='0',
                          InvocationID='b'*32, StartLimitAction='none', FailureAction='none',
                          Restart='on-failure', RestartMode='direct', RestartUSec='5s', StartLimitBurst='4',
                          RestartPreventExitStatus='78' if name == r.APP else '', UnitFileState='enabled',
                          StartLimitIntervalUSec='3min', Requires=r.DB, FragmentPath=str(next(iter(r.BASE[name]))),
                          DropInPaths=' '.join(map(str, [*list(r.BASE[name])[1:],r.TARGET[name]])))
            with patch.object(r, 'show', return_value=fields):
                self.assertEqual(r.service(name, True)[0], '1234')
                for key, value in [('Restart', 'always'), ('ActiveState', 'inactive'),
                                   ('RestartPreventExitStatus', '0'), ('RestartMode', 'normal'),
                                   ('StartLimitBurst', '5'), ('DropInPaths', '')]:
                    with patch.dict(fields, {key:value}), self.assertRaises(RuntimeError):
                        r.service(name, True)

    def _run(self, fail):
        with tempfile.TemporaryDirectory() as tmp:
            files = {Path(tmp)/n/r.NAME: data for n, data in zip(r.BASE, r.FILES.values())}
            initial = ('timer', 'processes')
            def stage(enabled):
                for path, expected in files.items():
                    self.assertEqual(path.exists(), enabled)
                    if enabled:
                        self.assertEqual(path.read_bytes(), expected)

            def state(enabled, held):
                stage(enabled)
                return ('timer','drift') if fail == 'process' and enabled else initial

            def action(*args):
                self.assertEqual(args, ('daemon-reload',))
                if fail == 'reload' and manager.call_count == 1:
                    raise RuntimeError('RELOAD')

            with patch.object(r, 'FILES', files), patch.object(r, 'directory'), patch.object(r, 'sync'), \
                    patch.object(r.os, 'fchmod', create=True), patch.object(r, 'files', side_effect=stage), \
                    patch.object(r, 'read', side_effect=lambda p:p.read_bytes()), \
                    patch.object(r, 'ctl', side_effect=action) as manager, patch.object(r,'snapshot',side_effect=state), \
                    patch.object(r, 'backup', return_value='moved' if fail == 'timer' else 'timer'):
                if fail:
                    with self.assertRaisesRegex(RuntimeError, 'IDENTITY|TIMER_DRIFT|RELOAD'):
                        r.transaction(True, initial, None)
                    stage(False)
                    self.assertEqual(manager.call_count, 1 if fail == 'timer' else 2)
                else:
                    r.transaction(True, initial, None)
                    stage(True)
                    r.transaction(False, initial, None)
                    stage(False)
                    self.assertEqual(manager.call_count, 2)

    def test_apply_undo(self):
        self._run(None)

    def test_timer_drift(self):
        self._run('timer')

    def test_process_changed(self):
        self._run('process')

    def test_reload_failed(self):
        self._run('reload')


if __name__ == '__main__':
    unittest.main()
