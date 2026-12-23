"""Offline source anchors for WI043. Also run the existing inventory checks."""
import csv
from pathlib import Path
import re

from sales_held_check import ROOT, check, inventory

WEB = ROOT / 'frontend/src'
JAVA = ROOT / 'src/main/java/com/atstudio/atstudio'
PACK = ROOT / 'deliverables/agent/WI-20261223-ATS-043-evidence-pack.md'
NESTED_IN = {
    'pages/admin/PlanPriceAnnouncement': 'pages/admin/SubscriptionManagePage',
    'pages/admin/UserSubscriptionCorrectionModal': 'pages/admin/UserSubscriptionManagePage',
    'components/track/AudioProcessingStatus': 'pages/admin/TrackManagePage',
}

# WI054–056, WI058–060 and WI062–064 moved these WI043 lines. Keep the historical matrix
# intact and still require every control, call, mapping and effect at its new line.
LINE_MOVES = {
    'pages/subscriber/SubscriptionManagePage': {1555: 1560},
    'pages/admin/UserSubscriptionCorrectionModal': {
        631: 680, 663: 716, 704: 759, 1080: 1147, 1107: 1174, 1169: 1240,
    },
    'userSubscriptions': {162: 163, 253: 254, 267: 268, 281: 282},
    'AdminSubscriptionCorrectionService': {191: 193, 251: 256, 277: 288},
    'pages/admin/MailCampaignsPage': {210: 211, 213: 214, 267: 270, 407: 423},
    'campaign/CampaignService': {58: 61, 91: 94},
    'pages/creator/TrackUploadPage': {301: 313, 344: 358},
    'TrackService': {88: 96, 416: 413, 490: 487},
    'pages/admin/PaymentOperationsPage': {
        810: 811, 908: 909, 949: 950, 969: 970, 1032: 1039, 1062: 1069, 1207: 1214,
        1289: 1296, 1313: 1320, 1465: 1472, 1915: 1922, 1933: 1940, 2053: 2060,
        2231: 2238, 2612: 2619, 2735: 2742, 2749: 2756, 2893: 2900, 2907: 2914, 3027: 3034,
    },
    'admin': {677: 679, 763: 765, 809: 811, 820: 822, 901: 903, 912: 914,
              923: 925, 978: 980, 989: 991, 1000: 1002},
    'AdminPaymentEntitlementCorrectionService': {126: 127, 180: 181, 203: 204},
    'AdminPaymentIncidentService': {40: 44},
    'AuthController': {33: 32, 67: 66, 73: 72, 84: 81},
}


def current_line(owner, original):
    moves = LINE_MOVES.get(owner, {})
    line = int(original)
    check(line not in moves.values(), 'expected WI043 coordinates for ' + owner)
    return moves.get(line, line)


def mounted(number, trigger, page, role):
    """Check route and lazy import together. A declared URL on its own proves neither."""
    router = read(WEB / 'router/index.tsx')
    routes = router.partition('const sellingRoutes')[2].partition('function pilotUser')[0]
    target = trigger.removeprefix('/admin/')
    block = routes.partition(f"path: '{target}',")[2].partition('path: ')[0]
    owner = NESTED_IN.get(page, page)
    lazy = re.search(r"const (\w+) = createLazyPage\(\s*\(\) => import\('@/" +
                     re.escape(owner) + r"'\)", router)
    check(lazy and '<' + lazy[1] + ' />' in block, 'mounted page ' + number)
    if owner != page:
        name = Path(page).name
        source = read(WEB / (owner + '.tsx'))
        module = './' + name if Path(page).parent == Path(owner).parent else '@/' + page
        check(f"import {name} from '{module}'" in source and re.search('<' + name + r'\s', source),
              'nested control ' + number)
    guard = {'B': 'businessOnly(', 'U': 'userPaymentOnly(', 'M': 'authRequired('}
    if role in guard:
        check(guard[role] in block, 'route guard ' + number)
    if role == 'A':
        check("path: '/admin',\n    element: adminOnly(<AdminLayout />)" in routes, 'admin layout')
    if number in {'18', '19', '20', '21', '22', '26', '29'}:
        area = 'signup' if number in {'20', '26'} else 'change'
        check(f"candidateGate(<{lazy[1]} />, '{area}')" in block, 'candidate gate ' + number)


def read(path):
    return path.read_text(encoding='utf8')


def tail(path, line):
    return '\n'.join(read(path).splitlines()[int(line) - 1:])


def client_path(source, verb):
    source = source.replace('postWithMail(', 'client.post(')
    source = source.replace('(path, body)', "('/admin/mail-campaigns', body)")
    source = source.replace("(path + '/' + id + '/publish')", "('/admin/mail-campaigns/{}/publish')")
    match = re.search(r"client\." + verb.lower() + r"(?:<[^;()]*>)?\(\s*['\x60]([^'\x60]+)", source)
    return re.sub(r'\$\{[^}]+\}', '{}', match[1]) if match else None


def ui(number, entry, trigger, caller, binding, verb, url, role):
    if number == '1':
        hits = [p.relative_to(WEB).as_posix() for p in WEB.rglob('*.ts*')
                if 'test' not in p.parts and '.test.' not in p.name
                for _ in range(read(p).count('/payments/billing-agreements/me'))]
        check(sorted(hits) == ['api/payments.ts', 'salesRelease/pcTest.ts']
              and 'client.get<' in tail(WEB / 'api/payments.ts', 144).splitlines()[0]
              and entry == trigger == caller == binding == '-', 'review standalone DELETE')
        return
    if number == '18':
        check(entry == '/login' and trigger == '/password-reset'
              and 'to="/password-reset"' in read(WEB / 'pages/auth/LoginPage.tsx'), 'login link')
        mounted('login', entry, 'pages/auth/LoginPage', role)
    else:
        check(trigger == entry, 'screen ' + number)
    page, lines = caller.split(':')
    mounted(number, trigger, page, role)
    control, call = (current_line(page, line) for line in lines.split('/'))
    component = WEB / (page + '.tsx')
    action = tail(component, control).splitlines()[0]
    check(re.search('onClick=|onSubmit=|useEffect\\(', action), 'control ' + number)
    if page == 'pages/admin/PaymentOperationsPage':
        panel, callback = {
            '4': ('RefundOperationPanel', 'onRequest'), '5': ('RefundTable', 'onApprove'),
            '6': ('RefundTable', 'onExecute'), '7': ('EntitlementCorrectionPanel', 'onRequest'),
            '8': ('EntitlementCorrectionTable', 'onApprove'), '9': ('EntitlementCorrectionTable', 'onExecute'),
            '13': ('SettlementOperationPanel', 'onImport'), '14': ('SettlementOperationPanel', 'onReconcile'),
            '15': ('SettlementTable', 'onIgnore'), '16': ('IncidentTable', 'onSave'),
        }[number]
        declarations = re.findall(r'^function (\w+)\(', '\n'.join(read(component).splitlines()[:int(control)]), re.M)
        check(declarations[-1:] == [panel] and callback in action, 'payment control ' + number)
    else:
        # For instance ForgotForm and ResetForm both declare onSubmit={handleSubmit}.
        def enclosing(line):
            prefix = '\n'.join(read(component).splitlines()[:int(line)])
            return re.findall(r'^(?:export (?:default )?)?function (\w+)\(', prefix, re.M)[-1:]

        owner = enclosing(control)
        check(owner and owner == enclosing(call), 'control owner ' + number)
        shared = {
            '2': 'handleChangePlan()',
            '10': 'handleCreateRequest()', '11': "openConfirmation('approve')",
            '12': "openConfirmation('execute')", '23': 'onSubmit={create}', '24': "type: 'publish'",
            '32': 'onSubmit={handleSubmit}', '36': 'handleStatusUpdate(channel)', '37': 'handleExport()',
        }
        if number in shared:
            check(shared[number] in action, 'shared control ' + number)
    snippet = tail(component, call).splitlines()[0]
    if binding != 'direct':
        location, name = binding.split()
        file, line = location.split(':')
        line = current_line(file, line)
        module = WEB / ('api/' + file + '.ts')
        exports = re.findall(r'export (?:async function|const) (\w+)',
                             '\n'.join(read(module).splitlines()[:int(line)]))
        check(name + '(' in snippet and re.search(
              r"import \{[^}]*\b" + name + r"\b[^}]*\} from '@/api/" + file + "'", read(component))
              and exports[-1:] == [name],
              'binding ' + number)
        snippet = '\n'.join(tail(module, line).splitlines()[:2])
        if 'postWithMail(' in snippet:
            check('return client.post<T>(path, body' in read(module), 'mail wrapper')
        if '>(path' in snippet:
            check("const path = '/admin/mail-campaigns'" in read(module), 'campaign base')
    check(client_path(snippet, verb) == re.sub(r'\{[^}]+\}', '{}', url[4:]), 'HTTP ' + number)


def verify(rows, evidence):
    section = evidence.partition('### Ordinary source matrix')[2].partition('\n### ')[0]
    matrix = [line.strip('|').strip().split(' | ') for line in section.splitlines()
              if re.match(r'^\| \d+ \| ', line)]
    check(len(matrix) == len(rows) == 37, 'matrix length')
    for index, (row, cells) in enumerate(zip(rows, matrix), 1):
        number, role, op, trigger, caller, binding, handler, method, marker, effect = cells
        verb, url = op.split()
        controller, line = handler.split(':')
        check([str(index), row['role'], row['operation'], row['controller']] ==
              [number, role, op, controller] and effect, 'inventory ' + number)
        ui(number, row['screen'], trigger, caller, binding, verb, url, role)
        path = JAVA / 'controller' / (controller + '.java')
        body = tail(path, current_line(controller, line)).split('\n    }', 1)[0]
        prefix = re.search(r'@RequestMapping\("([^"]+)"', read(path))
        suffix = re.search(r'"([^"]+)"', body.splitlines()[0])
        service, start = method.split(':')
        file, function = service.split('.')
        field = re.search('private final ' + Path(file).name + r' (\w+);', read(path))
        check(body.lstrip().startswith('@' + verb.title() + 'Mapping')
              and (prefix[1] if prefix else '') + (suffix[1] if suffix else '') == url
              and field and field[1] + '.' + function + '(' in body, 'controller ' + number)
        source = tail(JAVA / 'service' / (file + '.java'), current_line(file, start)).split('\n    }', 1)[0]
        check(' ' + function + '(' in source.splitlines()[0] and marker + '(' in source.split('{', 1)[1],
              'service ' + number)
    print('PASS 37 source rows / 36 UI call sites / 1 standalone API / 37 service markers')


if __name__ == '__main__':
    with Path(__file__).with_name('sales_held_operations.psv').open(encoding='utf8') as source:
        operations = list(csv.DictReader(source, delimiter='|'))
    inventory(operations)
    verify(operations, read(PACK))
