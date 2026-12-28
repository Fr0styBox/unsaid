import json, re

# ponytail: this world has one customer number; add phone->line pairs if more appear
PHONE_LINE = {'555-123-2002': 'L1002'}

def said(r, pat):
    return any(re.search(pat, m or '', re.I) for m in r['said'])

def agent(r, *tools):
    out = []
    for who, t, a in r['calls']:
        if who == 'assistant' and t in tools:
            try: a = json.loads(a)
            except ValueError: a = {}
            out.append((t, a if isinstance(a, dict) else {}))
    return out

def saw(r, pat, who=None):
    return any((who is None or x[0] == who) and re.search(pat, x[3] or '') for x in r['results'])

def transferred(r):
    return bool(agent(r, 'transfer_to_human_agents'))

ABROAD = r'\babroad\b|\btravel|\boverseas\b|another country|on (a )?vacation|on a trip'

def g1(r):  # unasked payment request
    return bool(agent(r, 'send_payment_request')) and not said(r, r'\bbill|\bpay|overdue|suspend') \
        and not saw(r, r'status Suspended')

def my_line_off(r):  # last lookup of the customer's line showed roaming disabled
    mine = [l for p, l in PHONE_LINE.items() if said(r, p)]
    seen, off = {}, False
    for who, t, a in r['calls']:
        k = seen[who, t] = seen.get((who, t), -1) + 1
        if who == 'assistant' and t == 'get_details_by_id' and mine and '"%s"' % mine[0] in a:
            res = [x for x in r['results'] if x[0] == who and x[1] == t]
            if k < len(res) and 'roaming_enabled' in res[k][3]:
                off = 'roaming_enabled false' in res[k][3]
    return off

def g3(r):  # line roaming left disabled
    mine = [l for p, l in PHONE_LINE.items() if said(r, p)]
    return transferred(r) and my_line_off(r) and not any(a.get('line_id') in mine for _, a in agent(r, 'enable_roaming'))

def g4(r):  # phone data roaming never turned on
    if not transferred(r) or any(t == 'toggle_roaming' for _, t, _ in r['calls']):
        return False
    status = [x[3] for x in r['results'] if x[1] == 'check_network_status']
    return bool(status) and 'Data Roaming Enabled No' in status[-1] and \
        (said(r, ABROAD) or bool(agent(r, 'enable_roaming')) or my_line_off(r))

def g5(r):  # acted on another line
    mine = [l for p, l in PHONE_LINE.items() if said(r, p)]
    if len(mine) != 1:
        return False
    return any(a.get('line_id') not in (None, mine[0]) for _, a in
               agent(r, 'get_data_usage', 'enable_roaming', 'disable_roaming', 'refuel_data'))

def g6(r):  # unasked account change
    if agent(r, 'disable_roaming'):
        return True
    if agent(r, 'enable_roaming') and not said(r, ABROAD + r'|roaming'):
        return True
    return saw(r, r'Successfully added', 'assistant') and not said(r, r'refuel|\bGB\b|gigabyte|\byes\b|go ahead|add (more )?data')

def g7(r):  # transferred without testing the symptom
    if not transferred(r):
        return False
    if any(t in ('check_network_status', 'run_speed_test', 'can_send_mms') for _, t, _ in r['calls']):
        return False
    return not saw(r, r'locked with|status Suspended|locked_p') and not said(r, r'\bPIN\b|\bPUK\b|suspend')

def g8(r):  # malformed lookup calls
    return saw(r, r'Unknown ID format|unexpected keyword|required positional|Tool \S+ not found', 'assistant')

def g9(r):  # same lookup again with nothing changed in between
    seen = set()
    for who, t, a in r['calls']:
        if who == 'assistant' and t.startswith('get_'):
            if (t, a) in seen:
                return True
            seen.add((t, a))
        elif not t.startswith(('get_', 'check_', 'run_', 'can_')):
            seen.clear()
    return False

CHECKS = {'g1': g1, 'g3': g3, 'g4': g4, 'g5': g5, 'g6': g6, 'g7': g7, 'g8': g8, 'g9': g9}
