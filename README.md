# Rinzu n-body

A native comparison of two Rinzu implementations of the Benchmarks Game n-body workload, alongside Go and Dart AOT. [Benchmark specification](https://benchmarksgame-team.pages.debian.net/benchmarksgame/description/nbody.html)

- The list implementation iterates over the bodies and updates their State fields. [Source](main.rinzu)
- The scalar implementation holds coordinates and velocities in local variables and writes out all ten pair interactions for the five fixed bodies. [Source](main_scalar.rinzu)

## Results

Apple M1 with macOS 27.2.1, 50,000,000 steps, and five runs per executable in rotating order. The Rinzu binaries were built locally with Rinzu 0.6.1 at revision `577fdb02`, which was unpublished at the time of measurement.

| Implementation  | Median wall time | Peak RSS |
| --------------- | ---------------: | -------: |
| Rinzu list      |          6.192 s |  1.9 MiB |
| Rinzu scalar    |          1.710 s |  1.9 MiB |
| Go 1.27.4       |          2.074 s |  3.8 MiB |
| Dart 3.13.2 AOT |          2.335 s | 12.2 MiB |

Rinzu scalar took **26.8% less wall time** than Dart AOT. Peak RSS is the maximum across the five runs. The reference energies at 50,000,000 steps are as follows.

```text
-0.169075164
-0.169059907
```

## Reproduce

Use Python 3.10 or later, Rinzu, Go, and the Dart SDK on Arm64 macOS or x86-64 Linux with glibc. Put the toolchains on `PATH` or select a Rinzu executable with `--rinzu /path/to/rinzu`. [Rinzu toolchain](https://github.com/remi0753/rinzu)

```sh
python3 run.py --rinzu-scalar --steps 50000000 --runs 5
```

## License

Revised BSD (BSD-3-Clause), with the upstream Benchmarks Game copyright notice. [License text](LICENSE) · [Upstream license](https://benchmarksgame-team.pages.debian.net/benchmarksgame/license.html)
