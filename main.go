package main

import (
	"fmt"
	"math"
	"os"
	"strconv"
)

const (
	solarMass   = 4 * math.Pi * math.Pi
	daysPerYear = 365.24
	dt          = 0.01
	usage       = "usage: nbody STEPS (a nonnegative integer)"
)

type body struct {
	x, y, z    float64
	vx, vy, vz float64
	mass       float64
}

type system [5]body

func planet(x, y, z, vx, vy, vz, mass float64) body {
	return body{x, y, z, vx * daysPerYear, vy * daysPerYear, vz * daysPerYear, mass * solarMass}
}

func solarSystem() system {
	return system{
		planet(0, 0, 0, 0, 0, 0, 1),
		// Jupiter
		planet(4.84143144246472090, -1.16032004402742839, -0.103622044471123109,
			0.00166007664274403694, 0.00769901118419740425, -0.0000690460016972063023, 0.000954791938424326609),
		// Saturn
		planet(8.34336671824457987, 4.12479856412430479, -0.403523417114321381,
			-0.00276742510726862411, 0.00499852801234917238, 0.0000230417297573763929, 0.000285885980666130812),
		// Uranus
		planet(12.8943695621391310, -15.1111514016986312, -0.223307578892655734,
			0.00296460137564761618, 0.00237847173959480950, -0.0000296589568540237556, 0.0000436624404335156298),
		// Neptune
		planet(15.3796971148509165, -25.9193146099879641, 0.179258772950371181,
			0.00268067772490389322, 0.00162824170038242295, -0.0000951592275491875870, 0.0000515138902046611451),
	}
}

func (bodies *system) offsetMomentum() {
	var px, py, pz float64
	for i := range bodies {
		b := &bodies[i]
		px += b.vx * b.mass
		py += b.vy * b.mass
		pz += b.vz * b.mass
	}
	sun := &bodies[0]
	sun.vx = -px / solarMass
	sun.vy = -py / solarMass
	sun.vz = -pz / solarMass
}

func (bodies *system) advance(steps int64) {
	for step := int64(0); step < steps; step++ {
		for i := 0; i < len(bodies)-1; i++ {
			a := &bodies[i]
			x, y, z, mass := a.x, a.y, a.z, a.mass
			vx, vy, vz := a.vx, a.vy, a.vz
			for j := i + 1; j < len(bodies); j++ {
				b := &bodies[j]
				dx, dy, dz := x-b.x, y-b.y, z-b.z
				squared := dx*dx + dy*dy + dz*dz
				magnitude := dt / (squared * math.Sqrt(squared))
				aScale, bScale := b.mass*magnitude, mass*magnitude
				vx -= dx * aScale
				vy -= dy * aScale
				vz -= dz * aScale
				b.vx += dx * bScale
				b.vy += dy * bScale
				b.vz += dz * bScale
			}
			a.vx, a.vy, a.vz = vx, vy, vz
		}
		for i := range bodies {
			b := &bodies[i]
			b.x += dt * b.vx
			b.y += dt * b.vy
			b.z += dt * b.vz
		}
	}
}

func (bodies *system) energy() float64 {
	var total float64
	for i := range bodies {
		a := &bodies[i]
		total += 0.5 * a.mass * (a.vx*a.vx + a.vy*a.vy + a.vz*a.vz)
		for j := i + 1; j < len(bodies); j++ {
			b := &bodies[j]
			dx, dy, dz := a.x-b.x, a.y-b.y, a.z-b.z
			distance := math.Sqrt(dx*dx + dy*dy + dz*dz)
			total -= a.mass * b.mass / distance
		}
	}
	return total
}

func main() {
	if len(os.Args) != 2 {
		fmt.Fprintln(os.Stderr, usage)
		os.Exit(2)
	}
	steps, err := strconv.ParseInt(os.Args[1], 10, 64)
	if err != nil || steps < 0 {
		fmt.Fprintln(os.Stderr, usage)
		os.Exit(2)
	}
	bodies := solarSystem()
	bodies.offsetMomentum()
	fmt.Printf("%.9f\n", bodies.energy())
	bodies.advance(steps)
	fmt.Printf("%.9f\n", bodies.energy())
}
