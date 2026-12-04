from argparse import ArgumentParser
import json
from math import dist, inf
from typing import Callable, Iterable, NamedTuple, Optional

from . import data, simulation

class Algorithm(NamedTuple):
    name: str
    function: Callable[[data.AbstractOilData], Iterable[str]]

ALGORITHMS = [
    Algorithm(name='Hardcoded', function=simulation.hardcoded_alg),
    Algorithm(name='Dynamic', function=simulation.dynamic_alg),
    Algorithm(name='Hardcoded+Dynamic', function=simulation.dynamic_hardcoded_alg),
    Algorithm(name='Computed', function=simulation.computed_alg),
    Algorithm(name='Computed+Dynamic', function=simulation.dynamic_computed_alg)
]

class ProgramArgs(NamedTuple):
    algorithm: Callable[[data.AbstractOilData], Iterable[str]]
    max_ticks: int | float
    json: bool

class Stats(NamedTuple):
    ticks: int
    data: data.OilData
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
    alg_msg = 'Please select an algorithm:\n'
    alg_msg += ''.join([f'({i}) {a.name}\n' for i, a in enumerate(ALGORITHMS)])
    alg_index = get_int(alg_msg)

    while alg_index < 0 or alg_index >= len(ALGORITHMS):
        print(f"Algorithm {alg_index} doesn't exist")
        alg_index = get_int(alg_msg)

    # Running simulation
    return ALGORITHMS[alg_index].function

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
        data=sim.data,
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
    print(f'- Heavy oil: {stats.data.heavy_oil}')
    print(f'- Light oil: {stats.data.light_oil}')
    print(f'- Petroleum gas: {stats.data.petroleum_gas}')
    print(f'- Lubricant: {stats.data.lubricant}')
    print(f'- Solid fuel: {stats.data.solid_fuel}')
    print(f'\nOverall error: {stats.error}')
    print(f'Completed in {stats.ticks} seconds (about {stats.hours}h {stats.mins}mins)')

    if stats.timed_out:
        print("Simulation didn't finish: TIMED OUT")

def create_arg_parser() -> ArgumentParser:
    parser = ArgumentParser(add_help=False)

    parser.add_argument(
        "--help",
        action='store_true',
        help='Show this help message and exit'
    )
    parser.add_argument(
        "-i",
        "--interactive",
        action='store_true',
        help='Prompt for missing values'
    )
    parser.add_argument(
        "-a",
        "--algorithm",
        type=int,
        choices=range(len(ALGORITHMS)),
        help='Algorithm index'
    )
    parser.add_argument(
        "-t",
        "--timeout",
        type=int,
        default=60*60*2, # 2 hours
        help='Maximum allowed simulated runtime, or 0 to disable the limit'
    )
    parser.add_argument(
        "-j",
        "--json",
        action='store_true',
        help='Format output as JSON'
    )

    return parser

def get_args() -> Optional[ProgramArgs]:
    parser = create_arg_parser()
    args = parser.parse_args()

    if args.help:
        parser.print_help()

        return None

    args.timeout = max(args.timeout, 0)

    # TODO Enable interactivity when no args specified

    if not args.interactive:
        pass # TODO Do some more validation

    alg = get_algorithm() if args.algorithm is None else ALGORITHMS[args.algorithm].function
    max_ticks = get_max_ticks() if args.timeout is None else args.timeout

    return ProgramArgs(algorithm=alg, max_ticks=max_ticks, json=args.json)

def main(args: ProgramArgs) -> None:
    sim = simulation.Simulator(args.algorithm)
    i = 0
    timed_out = False

    while sim.tick() and not timed_out:
        i += 1
        timed_out = i >= args.max_ticks

    stats = aggregate_stats(i, sim, timed_out)

    if args.json:
        print(json.dumps(stats._asdict(), default=data.serialize_oil_data))
    else:
        output_stats(stats)
