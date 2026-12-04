from math import dist, inf
from typing import Callable, Iterable, Optional

from . import data, simulation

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

def output_stats(
    ticks: int,
    sim: simulation.Simulator,
    timed_out: bool
) -> None:
    hours = ticks // (60 * 60)
    mins = round(ticks / 60) - 60 * hours
    error = dist(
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

    print('Results:')
    print(f'- Heavy oil: {sim.data.heavy_oil}')
    print(f'- Light oil: {sim.data.light_oil}')
    print(f'- Petroleum gas: {sim.data.petroleum_gas}')
    print(f'- Lubricant: {sim.data.lubricant}')
    print(f'- Solid fuel: {sim.data.solid_fuel}')
    print(f'\nOverall error: {error}')
    print(f'Completed in {ticks} seconds (about {hours}h {mins}mins)')

    if timed_out:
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

    output_stats(i, sim, timed_out)
