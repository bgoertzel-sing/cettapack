#!/usr/bin/env python3
"""p3b_checkd.py -- a long-lived process for the certificate check (and, separately, the emitter) of the router
(t-2026-12-07-cettapack-sc-p3b-cert-coverage-fixtures, order item 3).

P3A's profile: per pack about 25 ms of each Python process went to interpreter start, imports and compiling the module,
against 1-3 ms of checking. This process pays that once and then serves requests. It runs the same code: in 'replay'
mode it imports p3a_replay (standard library only) and calls p3a_replay.run(argv), the function the command line calls,
with the same arguments; in 'emit' mode it imports p3a_emit and calls emit(parse_args(argv)). The two modes are two
separate processes, so the checker never shares a process, a module or any state with the emitter. Nothing is kept
between requests but the imported code: every request re-reads the certificate and its context files.
This file itself imports only os, sys and time (standard library).

usage: p3b_checkd.py serve DIR replay|emit      serve requests until DIR/stop exists or SIGTERM
protocol: DIR/req.fifo carries one line per request, 'REQFILE RESPFIFO'. REQFILE holds the argument vector, one argument
per line (the command line after the program name). The answer is the line the command line would print, written to
RESPFIFO (opened when the client is reading it; given up after 20 s). DIR/pid, DIR/ready are written at start.
Client: p3b_checkd.sh (call DIR ARGS..), which falls back to a fresh process if the daemon is not there.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def handler(mode):
    sys.path.insert(0, HERE)
    if mode == 'replay':
        import p3a_replay

        def run(argv):
            line, _rc = p3a_replay.run(['p3a_replay.py'] + argv)
            return line
        return run
    if mode == 'emit':
        import p3a_emit

        def run(argv):
            try:
                return p3a_emit.emit(p3a_emit.parse_args(argv))
            except SystemExit as e:
                return 'P3A_EMIT FAIL exit %s' % (e,)
            except Exception as e:      # the command line would print a traceback and no 'P3A_EMIT ok' line
                return 'P3A_EMIT FAIL %s' % (repr(e)[:300],)
        return run
    raise SystemExit('mode must be replay or emit')


def respond(path, text, wait_s=20.0):
    """open the client's FIFO for writing without blocking forever on a client that went away"""
    t0 = time.time()
    while True:
        try:
            fd = os.open(path, os.O_WRONLY | os.O_NONBLOCK)
            break
        except OSError:
            if time.time() - t0 > wait_s:
                return False
            time.sleep(0.001)
    try:
        os.set_blocking(fd, True)
        os.write(fd, (text + '\n').encode())
    finally:
        os.close(fd)
    return True


def serve(d, mode):
    run = handler(mode)
    fifo = os.path.join(d, 'req.fifo')
    if not os.path.exists(fifo):
        os.mkfifo(fifo)
    fd = os.open(fifo, os.O_RDWR)          # keeps a writer open: no EOF between clients
    with open(os.path.join(d, 'pid'), 'w') as f:
        f.write('%d\n' % os.getpid())
    with open(os.path.join(d, 'ready'), 'w') as f:
        f.write('%s %d\n' % (mode, os.getpid()))
    buf, served = b'', 0
    while not os.path.exists(os.path.join(d, 'stop')):
        chunk = os.read(fd, 65536)
        if not chunk:
            continue
        buf += chunk
        while b'\n' in buf:
            line, buf = buf.split(b'\n', 1)
            parts = line.decode().split()
            if len(parts) == 1 and parts[0] == 'STOP':
                return served
            if len(parts) == 2 and parts[0] == 'MODULES':   # independence probe: every loaded module from outside the Python installation
                base = (os.path.realpath(sys.base_prefix), os.path.realpath(sys.prefix))
                own = sorted('%s=%s' % (k, getattr(m, '__file__', None)) for k, m in list(sys.modules.items())
                             if getattr(m, '__file__', None) and not os.path.realpath(m.__file__).startswith(base))
                respond(parts[1], 'CHECKD_MODULES %s %s' % (mode, ' '.join(own)))
                continue
            if len(parts) != 2:
                continue
            rq, rp = parts
            t0 = time.perf_counter()
            try:
                with open(rq) as f:
                    argv = f.read().split('\n')
                if argv and argv[-1] == '':
                    argv.pop()
                out = run(argv)
            except Exception as e:
                out = ('P3A_REPLAY REJECT reason=SCHEMA_INVALID where=checkd detail=%s' if mode == 'replay' else 'P3A_EMIT FAIL checkd %s') % repr(e)[:200].replace(' ', '_')
            ok = respond(rp, out)
            served += 1
            sys.stderr.write('CHECKD %s n=%d ms=%.2f delivered=%s %s\n' % (mode, served, (time.perf_counter() - t0) * 1000.0, ok, out[:100]))
            sys.stderr.flush()
    return served


if __name__ == '__main__':
    if len(sys.argv) != 4 or sys.argv[1] != 'serve':
        print(__doc__)
        sys.exit(2)
    n = serve(sys.argv[2], sys.argv[3])
    sys.stderr.write('CHECKD %s stopped after %d requests\n' % (sys.argv[3], n))
