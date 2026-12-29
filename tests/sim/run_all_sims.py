#!/usr/bin/env python3
"""
Run simulation testbenches and fail properly.

Without options it runs this library's own testbenches (tests/sim/tb_*.v).

To run the testbenches of the Papilio libraries that sit next to it (the five Phase 1
libraries by default):

    python run_all_sims.py --libraries
    python run_all_sims.py --libraries --root /path/to/folder/with/the/clones
    python run_all_sims.py --libraries papilio_spi_slave papilio_wishbone_bus

For every tb_*.v of a library the runner finds the gateware it needs by itself: it looks
for the modules the testbench instantiates in the library's gateware/ (and in the other
libraries under --root, skipping gateware/archive/), follows the modules those use, and
adds the include folders. No manifest or manual source list is needed.

A testbench passes only if vvp exits 0, prints no ERROR/FAIL/FAILED/TIMEOUT/MISMATCH word
and prints a PASS line. The process exit code is 1 if anything failed, or if a library
named on the command line has no testbench.
"""

import argparse
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "scripts"))

try:
    import run_sim
except ImportError:
    print("Error: Could not import run_sim module", file=sys.stderr)
    print(f"Looking in: {HERE.parent.parent / 'scripts'}", file=sys.stderr)
    sys.exit(1)

PHASE1_LIBRARIES = [
    "papilio_wishbone_bus",
    "papilio_spi_slave",
    "papilio_wishbone_register",
    "papilio_wishbone_bram",
    "papilio_wishbone_rgb_led",
]

HDL_SUFFIXES = {".v", ".sv"}
MODULE_DEF = re.compile(r"^\s*module\s+(\w+)", re.MULTILINE)


def strip_comments(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    return re.sub(r"//[^\n]*", "", text)


def gateware_files(library):
    """Verilog files under library/gateware, never the archive folder."""
    gateware = library / "gateware"
    if not gateware.is_dir():
        return []
    return sorted(p for p in gateware.rglob("*")
                  if p.is_file() and p.suffix in HDL_SUFFIXES
                  and "archive" not in p.relative_to(gateware).parts[:-1])


def build_index(libraries):
    """module name -> list of files defining it (own library first)."""
    index = {}
    for library in libraries:
        for path in gateware_files(library):
            for name in MODULE_DEF.findall(strip_comments(path.read_text(encoding="utf-8", errors="replace"))):
                index.setdefault(name, []).append(path)
    return index


def instantiated(text, names):
    """Names from `names` that the (comment-free) text instantiates."""
    found = set()
    for name in names:
        # "name #(...) inst (", "name inst (" and instance arrays "name inst[0:3] ("
        if re.search(rf"\b{re.escape(name)}\b\s*(#\s*\(|\w+\s*(\[[^\]]*\]\s*)?\()", text):
            found.add(name)
    return found


def resolve_sources(testbench, library, other_libraries):
    """Return (sources, include_dirs) for one testbench."""
    index = build_index([library] + [l for l in other_libraries if l != library])
    sources, queue, seen_modules = [], [testbench], set()
    seen_files = {testbench.resolve()}
    while queue:
        current = queue.pop()
        text = strip_comments(current.read_text(encoding="utf-8", errors="replace"))
        for name in sorted(instantiated(text, index) - seen_modules):
            seen_modules.add(name)
            path = index[name][0]
            if path.resolve() not in seen_files:
                seen_files.add(path.resolve())
                sources.append(path)
                queue.append(path)
    include_dirs = {library / "gateware", testbench.parent}   # testbench.parent: helpers next to the testbench
    for path in sources:
        include_dirs.add(path.parent)
        for part in path.parents:
            if part.name == "gateware":
                include_dirs.add(part)
    return [testbench] + sorted(sources), sorted(d for d in include_dirs if d.is_dir())


def run_testbench(testbench, library, other_libraries, oss_cad_path, build_dir):
    print(f"\n{'=' * 60}")
    print(f"Running: {library.name}/{testbench.name}")
    print("=" * 60)
    sources, include_dirs = resolve_sources(testbench, library, other_libraries)
    output = str(Path(build_dir) / f"{library.name}__{testbench.stem}.vvp")
    ok = run_sim.compile_verilog(
        sources=[str(s) for s in sources], output=output,
        include_dirs=[str(d) for d in include_dirs], standard="2012", oss_cad_path=oss_cad_path)
    if not ok:
        return False
    return run_sim.run_simulation(output, oss_cad_path=oss_cad_path, require_pass=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run Papilio simulation testbenches")
    parser.add_argument("--libraries", nargs="*", metavar="NAME",
                        help="run the testbenches of these libraries under --root "
                             "(no names = the five Phase 1 libraries)")
    parser.add_argument("--root", type=Path, default=HERE.parent.parent.parent,
                        help="folder that holds the library clones (default: the folder above this library)")
    args = parser.parse_args(argv)

    print("=" * 60)
    print("Papilio Dev Tools - Simulation Test Runner")
    print("=" * 60)
    oss_cad_path = run_sim.setup_environment()

    jobs, problems = [], []
    if args.libraries is None:
        library = HERE.parent.parent
        jobs += [(tb, library, [library]) for tb in sorted(HERE.glob("tb_*.v"))]
        if not jobs:
            problems.append(f"{library.name}: no tb_*.v testbench found")
    else:
        names = args.libraries or PHASE1_LIBRARIES
        root = args.root.resolve()
        libraries = []
        for name in names:
            library = root / name
            if not library.is_dir():
                problems.append(f"{name}: not found under {root}")
            else:
                libraries.append(library)
        everything = sorted(p for p in root.iterdir() if (p / "gateware").is_dir()) if root.is_dir() else []
        for library in libraries:
            testbenches = sorted((library / "tests" / "sim").glob("tb_*.v"))
            if not testbenches:
                problems.append(f"{library.name}: no tests/sim/tb_*.v testbench found")
            jobs += [(tb, library, everything) for tb in testbenches]

    results = []
    with tempfile.TemporaryDirectory() as build_dir:
        for testbench, library, others in jobs:
            results.append((f"{library.name}/{testbench.name}",
                            run_testbench(testbench, library, others, oss_cad_path, build_dir)))

    print(f"\n{'=' * 60}")
    print("Test Summary")
    print("=" * 60)
    for name, ok in results:
        print(f"{'[PASS]' if ok else '[FAIL]'}: {name}")
    for problem in problems:
        print(f"[FAIL]: {problem}")
    passed = sum(1 for _, ok in results if ok)
    failed = len(results) - passed + len(problems)
    print(f"\nTotal: {len(results)} | Passed: {passed} | Failed: {failed}")
    if failed == 0 and results:
        print("\n*** All simulation tests passed! ***")
        return 0
    print(f"\n*** {failed if failed else 'no'} test(s) failed or missing! ***")
    return 1


if __name__ == "__main__":
    sys.exit(main())
