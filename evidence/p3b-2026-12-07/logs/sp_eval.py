import re, sys
arms = {}
for l in open(sys.argv[1]):
    m = re.match(r'^== (\S+) ([0-9a-f]{8}) markers: (.*)$', l.rstrip('\n'))
    if m: arms[m.group(1)] = (m.group(2), ' '.join(m.group(3).split()))
plain = arms.get('plain', ('?', ''))[0]
for t, (h, mk) in sorted(arms.items()):
    print('SP_ARM %s answers_vs_plain=%s markers=%s' % (t, 'EQ' if h == plain else 'DIFF', mk or '-'))
part = sorted(t for t, (h, mk) in arms.items() if 'partial 1' in mk)
fb = sorted(t for t, (h, mk) in arms.items() if 'fellback' in mk)
ok = bool(part) and all(arms[t][0] == plain for t in part) and all(arms[t][0] == plain for t in fb)
print('SP_VERDICT %s: partial-prefix arms %s == plain: %s; full-fallback arms %s == plain: %s; other arms differing from plain: %s' % (
    'PASS' if ok else 'FAIL', part, all(arms[t][0] == plain for t in part), fb, all(arms[t][0] == plain for t in fb),
    sorted(t for t, (h, mk) in arms.items() if h != plain)))
