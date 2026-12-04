from math import dist, inf
from typing import Callable, Iterable, NamedTuple, Optional

from . import data, simulation

class Stats(NamedTuple):
    ticks: int
    sim: simulation.Simulator
    timed_out: bool
    hours: int
    mins: int
    error: float

def get_int(msg: Optional[str]) -> int:
    while True:
        try:
            return int(input(msg))
        except ValueError:
            print('Please enter an integer')

def get_algorithm() -> Callable[[data.AbstractOilData], Iterable[str]]:
    algs: list[Callable[[data.AbstractOilData], Iterable[str]]] = [
        simulation.hardcoded_alg,
        simulation.dynamic_alg,
        simulation.dynamic_hardcoded_alg,
        simulation.computed_alg,
        simulation.dynamic_computed_alg
    ]
    alg_msg = \
        'Please select an algorithm:\n' \
        '(0) Hardcoded\n' \
        '(1) Dynamic\n' \
        '(2) Hardcoded+Dynamic\n' \
        '(3) Computed\n' \
        '(4) Computed+Dynamic\n'

    alg_index = get_int(alg_msg)

    while alg_index < 0 or alg_index >= len(algs):
        print(f"Algorithm {alg_index} doesn't exist")
        alg_index = get_int(alg_msg)

    # Running simulation
    return algs[alg_index]

def get_max_ticks() -> int | float:
    prompt = 'Enter the maximum amount of seconds the algorithm should simulate, or 0 to disable the limit: '
    max_ticks = get_int(prompt)

    while max_ticks < 0:
        print('Must be at least 1, or 0 to disable')
        max_ticks = get_int(prompt)

    return inf if max_ticks == 0 else max_ticks

def aggregate_stats(
    ticks: int,
    sim: simulation.Simulator,
    timed_out: bool
):
    hours = ticks // (60 * 60)

    return Stats(
        ticks=ticks,
        sim=sim,
        timed_out=timed_out,
        hours=hours,
        mins=round(ticks / 60) - 60 * hours,
        error=dist(
            (
                sim.data.target.heavy_oil,
                sim.data.target.light_oil,
                sim.data.target.petroleum_gas,
                sim.data.target.solid_fuel,
                sim.data.target.lubricant
            ),
            (
                sim.data.heavy_oil,
                sim.data.light_oil,
                sim.data.petroleum_gas,
                sim.data.solid_fuel,
                sim.data.lubricant
            )
        )
    )

def output_stats(stats: Stats) -> None:
    print('Results:')
    print(f'- Heavy oil: {stats.sim.data.heavy_oil}')
    print(f'- Light oil: {stats.sim.data.light_oil}')
    print(f'- Petroleum gas: {stats.sim.data.petroleum_gas}')
    print(f'- Lubricant: {stats.sim.data.lubricant}')
    print(f'- Solid fuel: {stats.sim.data.solid_fuel}')
    print(f'\nOverall error: {stats.error}')
    print(f'Completed in {stats.ticks} seconds (about {stats.hours}h {stats.mins}mins)')

    if stats.timed_out:
        print("Simulation didn't finish: TIMED OUT")

def main() -> None:
    alg = get_algorithm()
    max_ticks = get_max_ticks()
    sim = simulation.Simulator(alg)
    i = 0
    timed_out = False

    while sim.tick() and not timed_out:
        i += 1
        timed_out = i >= max_ticks

    output_stats(aggregate_stats(i, sim, timed_out))
