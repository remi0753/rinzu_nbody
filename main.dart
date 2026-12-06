import 'dart:io';
import 'dart:math' as math;

const solarMass = 4 * math.pi * math.pi;
const daysPerYear = 365.24;
const dt = 0.01;
const usage = 'usage: nbody STEPS (a nonnegative integer)';

final class Body {
  double x, y, z;
  double vx, vy, vz;
  final double mass;

  Body(this.x, this.y, this.z, double vx, double vy, double vz, double mass)
    : vx = vx * daysPerYear,
      vy = vy * daysPerYear,
      vz = vz * daysPerYear,
      mass = mass * solarMass;
}

List<Body> solarSystem() => [
  Body(0, 0, 0, 0, 0, 0, 1),
  // Jupiter
  Body(
    4.84143144246472090,
    -1.16032004402742839,
    -0.103622044471123109,
    0.00166007664274403694,
    0.00769901118419740425,
    -0.0000690460016972063023,
    0.000954791938424326609,
  ),
  // Saturn
  Body(
    8.34336671824457987,
    4.12479856412430479,
    -0.403523417114321381,
    -0.00276742510726862411,
    0.00499852801234917238,
    0.0000230417297573763929,
    0.000285885980666130812,
  ),
  // Uranus
  Body(
    12.8943695621391310,
    -15.1111514016986312,
    -0.223307578892655734,
    0.00296460137564761618,
    0.00237847173959480950,
    -0.0000296589568540237556,
    0.0000436624404335156298,
  ),
  // Neptune
  Body(
    15.3796971148509165,
    -25.9193146099879641,
    0.179258772950371181,
    0.00268067772490389322,
    0.00162824170038242295,
    -0.0000951592275491875870,
    0.0000515138902046611451,
  ),
];

void offsetMomentum(List<Body> bodies) {
  var px = 0.0, py = 0.0, pz = 0.0;
  for (final body in bodies) {
    px += body.vx * body.mass;
    py += body.vy * body.mass;
    pz += body.vz * body.mass;
  }
  final sun = bodies[0];
  sun.vx = -px / solarMass;
  sun.vy = -py / solarMass;
  sun.vz = -pz / solarMass;
}

void advance(List<Body> bodies, int steps) {
  final count = bodies.length;
  for (var step = 0; step < steps; step++) {
    for (var i = 0; i < count - 1; i++) {
      final a = bodies[i];
      final x = a.x, y = a.y, z = a.z, mass = a.mass;
      var vx = a.vx, vy = a.vy, vz = a.vz;
      for (var j = i + 1; j < count; j++) {
        final b = bodies[j];
        final dx = x - b.x, dy = y - b.y, dz = z - b.z;
        final squared = dx * dx + dy * dy + dz * dz;
        final magnitude = dt / (squared * math.sqrt(squared));
        final aScale = b.mass * magnitude, bScale = mass * magnitude;
        vx -= dx * aScale;
        vy -= dy * aScale;
        vz -= dz * aScale;
        b.vx += dx * bScale;
        b.vy += dy * bScale;
        b.vz += dz * bScale;
      }
      a.vx = vx;
      a.vy = vy;
      a.vz = vz;
    }
    for (final body in bodies) {
      body.x += dt * body.vx;
      body.y += dt * body.vy;
      body.z += dt * body.vz;
    }
  }
}

double energy(List<Body> bodies) {
  var total = 0.0;
  for (var i = 0; i < bodies.length; i++) {
    final a = bodies[i];
    total += 0.5 * a.mass * (a.vx * a.vx + a.vy * a.vy + a.vz * a.vz);
    for (var j = i + 1; j < bodies.length; j++) {
      final b = bodies[j];
      final dx = a.x - b.x, dy = a.y - b.y, dz = a.z - b.z;
      final distance = math.sqrt(dx * dx + dy * dy + dz * dz);
      total -= a.mass * b.mass / distance;
    }
  }
  return total;
}

void main(List<String> args) {
  final steps = args.length == 1 ? int.tryParse(args.single, radix: 10) : null;
  if (steps == null || steps < 0) {
    stderr.writeln(usage);
    exit(2);
  }
  final bodies = solarSystem();
  offsetMomentum(bodies);
  print(energy(bodies).toStringAsFixed(9));
  advance(bodies, steps);
  print(energy(bodies).toStringAsFixed(9));
}
