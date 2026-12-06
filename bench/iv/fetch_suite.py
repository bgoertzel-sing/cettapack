"""Fetch zariuq/ChainerGame-benchmarks at the pinned commit (public repository; nothing is vendored into cettapack)
and check the tarball's sha256. usage: fetch_suite.py DESTDIR  -> DESTDIR/ChainerGame-benchmarks-<commit>/"""
import hashlib, io, os, sys, tarfile, urllib.request
COMMIT = '75f1ca9a95b6394b7fb593642796aff4729230f9'
SHA256 = '20e389bde9ba814e7fa634eb30f35f976cf91834ae1b29a10b33463dc95eb555'  # codeload tar.gz of COMMIT
dest = sys.argv[1] if len(sys.argv) > 1 else '.'
data = urllib.request.urlopen('https://codeload.github.com/zariuq/ChainerGame-benchmarks/tar.gz/' + COMMIT, timeout=120).read()
got = hashlib.sha256(data).hexdigest()
if got != SHA256: sys.exit('sha256 mismatch: %s' % got)
os.makedirs(dest, exist_ok=True); tarfile.open(fileobj=io.BytesIO(data)).extractall(dest)
print(os.path.join(dest, 'ChainerGame-benchmarks-' + COMMIT), got)
