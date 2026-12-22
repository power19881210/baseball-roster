import os, sys, json, subprocess, tempfile, glob, re
def run(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'FAIL {a[:3]}: {r.stdout} {r.stderr}')
    return r.stdout
def q(s): 
    assert "'" not in s, s
    return "'" + s + "'"
def post(msi, tokens, extra_sql):
    d = tempfile.mkdtemp()
    cp = os.path.join(d, '_ForceCodepage.idt')
    open(cp, 'wb').write(b'\r\n\r\n950\t_ForceCodepage\r\n\x00')
    run('msibuild', msi, '-i', cp)
    assert '950' in run('msiinfo', 'export', msi, '_ForceCodepage')
    dd = os.path.join(d, 'dump'); os.makedirs(dd)
    run('msidump', '-d', dd, msi)
    n = 0
    for f in glob.glob(dd + '/*.idt'):
        t = os.path.basename(f)[:-4]
        if t.startswith('_'): continue
        L = open(f, encoding='utf-8', errors='replace', newline='').read().split('\r\n')
        if len(L) < 3: continue
        cols = L[0].split('\t'); keys = L[2].split('\t')[1:]
        for row in L[3:]:
            if 'QZ' not in row: continue
            v = row.split('\t')
            if not re.search(r'QZ\d{4}QZ', row): continue
            sets = []
            for c, x in zip(cols, v):
                if re.search(r'QZ\d{4}QZ', x):
                    assert c not in keys, (t, c)
                    nx = re.sub(r'QZ\d{4}QZ', lambda m: tokens[m.group(0)], x)
                    sets.append(f'`{c}`={q(nx)}')
            where = ' AND '.join(f'`{k}`={q(v[cols.index(k)])}' for k in keys)
            run('msibuild', msi, '-q', f'UPDATE `{t}` SET {", ".join(sets)} WHERE {where}'); n += 1
    for s in extra_sql: run('msibuild', msi, '-q', s)
    # verify no token left
    dd2 = os.path.join(d, 'dump2'); os.makedirs(dd2); run('msidump', '-d', dd2, msi)
    for f in glob.glob(dd2 + '/*.idt'):
        s = open(f, encoding='utf-8').read()
        assert not re.search(r'QZ\d{4}QZ', s), f
    return n
