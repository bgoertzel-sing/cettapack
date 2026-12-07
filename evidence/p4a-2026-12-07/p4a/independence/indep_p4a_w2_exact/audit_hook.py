
import sys, runpy, json
ev = []
def h(e, a):
    if e == 'open' and a and isinstance(a[0], (str, bytes)): ev.append(['open', str(a[0])])
    elif e == 'import': ev.append(['import', a[0], str(a[1]) if len(a) > 1 else ''])
    elif e == 'compile' and len(a) > 1: ev.append(['compile', str(a[1])])
sys.addaudithook(h)
sys.argv = sys.argv[2:]
try: runpy.run_path(sys.argv[0], run_name='__main__')
except SystemExit as x: ev.append(['exit', str(x.code)])
json.dump(ev, open('/home/openclaw/research-agent/projects/cettapack/scratch/p4a/ev/indep_p4a_w2_exact/audit_events.json', 'w'))
