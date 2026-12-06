#!/usr/bin/env python3
"""Build and compare native n-body implementations."""

import argparse
import math
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SOURCE = Path(__file__).resolve().parent
DEFAULT_STEPS = 50_000_000
MAX_STEPS = 2**63 - 1
TOLERANCE = 1.0e-8
EXPECTED = {
    0: (-0.169075164, -0.169075164),
    1000: (-0.169075164, -0.169087605),
    DEFAULT_STEPS: (-0.169075164, -0.169059907),
}
ENERGY = re.compile(rb"(-?[0-9]+\.[0-9]{9})\n(-?[0-9]+\.[0-9]{9})\n")


def command(args, env, work):
    return subprocess.run(args, cwd=work, env=env, capture_output=True)


def checked(args, env, work):
    result = command(args, env, work)
    if result.returncode:
        detail = (result.stderr or result.stdout).decode(errors="replace").strip()
        raise RuntimeError(f"{args[0]} failed ({result.returncode}):\n{detail[-4096:]}")
    return result


def build(args, env, work):
    rinzu_source = Path("main.rinzu")
    go_source = Path("main.go")
    dart_source = Path("main.dart")
    for source in (rinzu_source, go_source, dart_source):
        shutil.copyfile(SOURCE / source, work / source)

    configs = []
    if args.baseline_rinzu:
        configs.append(("Rinzu (baseline)", args.baseline_rinzu, "rinzu-baseline"))
    configs.append(("Rinzu", args.rinzu, "rinzu"))
    programs = {}
    for language, requested, name in configs:
        tool = executable(requested)
        version(language, [tool, "--version"], env, work)
        output = work / name
        checked([tool, "build", rinzu_source, "--output", output], env, work)
        programs[language] = output

    if args.rinzu_scalar:
        scalar_tool = executable(args.rinzu)
        scalar = Path("main_scalar.rinzu")
        shutil.copyfile(SOURCE / scalar, work / scalar)
        output = work / "rinzu-scalar"
        checked([scalar_tool, "build", scalar, "--output", output], env, work)
        programs["Rinzu (scalar)"] = output

    go = executable("go")
    version("Go", [go, "version"], env, work)
    programs["Go"] = work / "go-nbody"
    checked(
        [go, "build", "-pgo=off", "-trimpath", "-o", programs["Go"], go_source],
        env,
        work,
    )

    dart = executable("dart")
    version("Dart", [dart, "--version"], env, work)
    programs["Dart"] = work / "dart-nbody"
    checked(
        [
            dart,
            "--suppress-analytics",
            "compile",
            "exe",
            dart_source,
            "-o",
            programs["Dart"],
        ],
        env,
        work,
    )
    return programs


def executable(name):
    path = shutil.which(name)
    if path is None:
        raise RuntimeError(f"executable not found: {name}")
    return Path(path).resolve()


def version(label, args, env, work):
    result = checked(args, env, work)
    description = (result.stdout + result.stderr).decode().strip()
    print(f"{label}: {description}", flush=True)


def read_energies(output, label):
    match = ENERGY.fullmatch(output)
    if match is None:
        raise RuntimeError(
            f"{label} must print two energies with nine decimal places: {output!r}"
        )
    return tuple(float(value) for value in match.groups())


def verify(output, expected, label):
    energies = read_energies(output, label)
    if any(
        not math.isclose(actual, target, rel_tol=0.0, abs_tol=TOLERANCE)
        for actual, target in zip(energies, expected, strict=True)
    ):
        raise RuntimeError(f"{label} returned {energies}, expected {expected}")


def verify_examples(programs, env, work):
    for label, program in programs.items():
        for steps in (0, 1000):
            result = checked([program, str(steps)], env, work)
            verify(result.stdout, EXPECTED[steps], f"{label}, N={steps}")
        for invalid in ([], ["-1"], ["abc"], [str(MAX_STEPS + 1)], ["0", "0"]):
            result = command([program, *invalid], env, work)
            if result.returncode == 0 or result.stdout:
                raise RuntimeError(f"{label} accepted invalid arguments {invalid!r}")
    print(
        "Verified zero steps, the official 1,000-step example, and invalid arguments.",
        flush=True,
    )


def measure(program, steps, env, work):
    with tempfile.TemporaryFile(dir=work) as stdout, tempfile.TemporaryFile(
        dir=work
    ) as stderr:
        start = time.perf_counter()
        with subprocess.Popen(
            [program, str(steps)], cwd=work, env=env, stdout=stdout, stderr=stderr
        ) as child:
            try:
                _, status, usage = os.wait4(child.pid, 0)
            except BaseException:
                child.kill()
                child.wait()
                raise
            child.returncode = os.waitstatus_to_exitcode(status)
            elapsed = time.perf_counter() - start
        if child.returncode != 0:
            stderr.seek(0)
            detail = stderr.read().decode(errors="replace").strip()
            raise RuntimeError(
                f"{program.name} failed ({child.returncode}):\n{detail[-4096:]}"
            )
        stdout.seek(0)
        # wait4 reports bytes on macOS and KiB on Linux.
        unit = 1 if sys.platform == "darwin" else 1024
        return elapsed, usage.ru_maxrss * unit, stdout.read()


def benchmark(args, programs, env, work):
    expected = EXPECTED.get(args.steps)
    if expected is None:
        output = checked([programs["Go"], str(args.steps)], env, work).stdout
        expected = read_energies(output, "Go reference")
        verify(output, (EXPECTED[0][0], expected[1]), "Go reference")

    print(f"{args.steps:,} steps, {args.runs} timed runs per executable", flush=True)
    labels = list(programs)
    observations = {label: [] for label in labels}
    for index in range(args.runs):
        rotate = index % len(labels)
        for label in labels[rotate:] + labels[:rotate]:
            print(f"Run {index + 1}/{args.runs}: {label}", file=sys.stderr, flush=True)
            elapsed, rss, output = measure(programs[label], args.steps, env, work)
            verify(output, expected, f"{label}, run {index + 1}")
            observations[label].append((elapsed, rss))
            print(f"  {elapsed:.3f} s, {rss / 2**20:.1f} MiB peak RSS", file=sys.stderr)

    print(f"\n{'Language':<18}{'Median (s)':>12}{'Peak RSS (MiB)':>17}")
    for label, samples in observations.items():
        elapsed = statistics.median(seconds for seconds, _ in samples)
        rss = max(peak for _, peak in samples)
        print(f"{label:<18}{elapsed:12.3f}{rss / 2**20:17.1f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--rinzu", default=os.environ.get("RINZU", "rinzu"), help="Rinzu CLI"
    )
    parser.add_argument(
        "--baseline-rinzu", help="optional earlier Rinzu CLI to compare"
    )
    parser.add_argument(
        "--steps", type=int, default=DEFAULT_STEPS, help="default: %(default)s"
    )
    parser.add_argument("--runs", type=int, default=3, help="default: %(default)s")
    parser.add_argument(
        "--check-only", action="store_true", help="build and verify examples"
    )
    parser.add_argument(
        "--rinzu-scalar",
        action="store_true",
        help="also benchmark a Rinzu kernel specialized for the five bodies",
    )
    args = parser.parse_args()
    if not 0 <= args.steps <= MAX_STEPS:
        parser.error(f"--steps must be between 0 and {MAX_STEPS}")
    if args.runs < 1:
        parser.error("--runs must be positive")
    if sys.platform not in ("darwin", "linux"):
        parser.error("peak RSS collection requires macOS or Linux")

    print(
        f"Host: {platform.system()} {platform.release()} {platform.machine()}",
        flush=True,
    )
    with tempfile.TemporaryDirectory(prefix="rinzu-nbody-") as directory:
        work = Path(directory)
        (work / "tmp").mkdir()
        env = dict(
            os.environ,
            LC_ALL="C",
            TMPDIR=str(work / "tmp"),
            RINZU_CACHE_DIR=str(work / "rinzu-cache"),
            GOCACHE=str(work / "go-cache"),
            GOPATH=str(work / "go-path"),
            GOENV="off",
            GOFLAGS="",
            GO111MODULE="off",
            CGO_ENABLED="0",
            GOMAXPROCS="1",
            GOTOOLCHAIN="local",
            GOTELEMETRY="off",
            PUB_CACHE=str(work / "pub-cache"),
            XDG_CONFIG_HOME=str(work / "config"),
        )
        programs = build(args, env, work)
        verify_examples(programs, env, work)
        if not args.check_only:
            benchmark(args, programs, env, work)


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError) as error:
        sys.exit(str(error))
