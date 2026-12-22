"""Run every test file in a process of its own, six at a time (two to three minutes), and add up: python ai-docs/tools/suite.py [LOGDIR]

`python -m unittest discover -s tests` runs the same tests one after the other. Exit code 1 when a file fails; its log is printed."""
import concurrent.futures
import glob
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def one(name):
    r = subprocess.run([sys.executable, "-m", "unittest", "tests." + name], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    return name, r.returncode, r.stdout + r.stderr


def main():
    logs = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="mpw-suite-")
    os.makedirs(logs, exist_ok=True)
    names = sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(ROOT, "tests", "test_*.py")))
    run = skipped = 0
    bad = []
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        for name, code, said in pool.map(one, names):
            with open(os.path.join(logs, name + ".log"), "w", encoding="utf-8") as f:
                f.write(said)
            run += sum(int(n) for n in re.findall(r"^Ran (\d+) test", said, re.M))
            skipped += sum(int(n) for n in re.findall(r"skipped=(\d+)", said))
            if code or not re.search(r"^Ran \d+ test", said, re.M):
                bad.append(name)
                print("FAIL %s\n%s" % (name, said[-3000:]))
    print("%d run, %d skipped, %s; logs in %s" % (run, skipped, "failed: " + ", ".join(bad) if bad else "no failures", logs))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
