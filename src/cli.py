#!/usr/bin/python3

from argparse import ArgumentParser, Namespace
import csv
import json
from math import dist, inf
import sys
from typing import Callable, Iterable, Literal, NamedTuple, Optional

from . import data, simulation

OutputFormat = Optional[Literal['json']]
CURRENT_HEAVY_OIL_HEADER = 'heavy_oil'
CURRENT_LIGHT_OIL_HEADER = 'light_oil'
CURRENT_PETROLEUM_GAS_HEADER = 'petroleum_gas'
CURRENT_LUBRICANT_HEADER = 'lubricant'
CURRENT_SOLID_FUEL_HEADER = 'solid_fuel'
TARGET_HEAVY_OIL_HEADER = 'target_heavy_oil'
TARGET_LIGHT_OIL_HEADER = 'target_light_oil'
TARGET_PETROLEUM_GAS_HEADER = 'target_petroleum_gas'
TARGET_LUBRICANT_HEADER = 'target_lubricant'
TARGET_SOLID_FUEL_HEADER = 'target_solid_fuel'

class Algorithm(NamedTuple):
    name: str
    function: Callable[[data.AbstractOilData], Iterable[str]]

ALGORITHMS = [
    Algorithm(
        name='Hardcoded',
        function=simulation.hardcoded_alg
    ),
    Algorithm(
        name='Dynamic',
        function=simulation.dynamic_alg
    ),
    Algorithm(
        name='Hardcoded+Dynamic',
        function=simulation.dynamic_hardcoded_alg
    ),
    Algorithm(
        name='Computed',
        function=simulation.computed_alg
    ),
    Algorithm(
        name='Computed+Dynamic',
        function=simulation.dynamic_computed_alg
    )
]

class ProgramArgs(NamedTuple):
    initial_states: Iterable[data.AbstractOilData]
    algorithm: Callable[[data.AbstractOilData], Iterable[str]]
    max_ticks: int | float
    format: OutputFormat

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

def _print_text_stats(stats: list[Stats]) -> None:
    print('Results:')

    for s in stats:
        print(f'\n- Heavy oil: {s.data.heavy_oil}')
        print(f'- Light oil: {s.data.light_oil}')
        print(f'- Petroleum gas: {s.data.petroleum_gas}')
        print(f'- Lubricant: {s.data.lubricant}')
        print(f'- Solid fuel: {s.data.solid_fuel}')
        print(f'\nOverall error: {s.error}')
        print(f'Completed in {s.ticks} seconds (about {s.hours}h {s.mins}mins)')

        if s.timed_out:
            print("Simulation didn't finish: TIMED OUT")

def _print_json_stats(stats: list[Stats]) -> None:
    print(json.dumps(
        [s._asdict() for s in stats],
        default=data.OilData.serialize,
        separators=(',', ':')
    ))

def _create_arg_parser() -> ArgumentParser:
    parser = ArgumentParser(add_help=False)

    parser.add_argument(
        '--help',
        action='store_true',
        help='Show this help message and exit.'
    )
    parser.add_argument(
        '-i',
        '--interactive',
        action='store_true',
        help='Prompt for missing values. Assumed if no arguments passed.'
    )
    parser.add_argument(
        '-a',
        '--algorithm',
        type=int,
        choices=range(len(ALGORITHMS)),
        help='Algorithm index. Required unless -i set.'
    )
    parser.add_argument(
        '-t',
        '--timeout',
        type=int,
        default=0,
        help='Maximum allowed simulated runtime. 0 to disable the limit. Defaults to 0.'
    )
    parser.add_argument(
        '-j',
        '--json',
        action='store_true',
        help='Format output as JSON'
    )
    parser.add_argument(
        '-f',
        '--file',
        type=str,
        help='The path to a CSV file containing starting values.'
    )

    return parser

def _parse_csv_row(row: dict[str, str]) -> data.OilData:
    return data.OilData(
        data.OilDataRecord(
            heavy_oil = int(row[TARGET_HEAVY_OIL_HEADER]),
            light_oil = int(row[TARGET_LIGHT_OIL_HEADER]),
            petroleum_gas = int(row[TARGET_PETROLEUM_GAS_HEADER]),
            lubricant = int(row[TARGET_LUBRICANT_HEADER]),
            solid_fuel = int(row[TARGET_SOLID_FUEL_HEADER])
        ),
        current=data.OilDataRecord(
            heavy_oil = int(row[CURRENT_HEAVY_OIL_HEADER]),
            light_oil = int(row[CURRENT_LIGHT_OIL_HEADER]),
            petroleum_gas = int(row[CURRENT_PETROLEUM_GAS_HEADER]),
            lubricant = int(row[CURRENT_LUBRICANT_HEADER]),
            solid_fuel = int(row[CURRENT_SOLID_FUEL_HEADER])
        )
    )

def parse_csv(*args, **kwargs) -> Optional[list[data.OilData]]:
    try:
        with open(*args, **kwargs) as file:
            reader = csv.DictReader(file)
            states: list[data.OilData] = []
            row = next(reader)
            headers = [
                CURRENT_HEAVY_OIL_HEADER,
                CURRENT_LIGHT_OIL_HEADER,
                CURRENT_PETROLEUM_GAS_HEADER,
                CURRENT_LUBRICANT_HEADER,
                CURRENT_SOLID_FUEL_HEADER,
                TARGET_HEAVY_OIL_HEADER,
                TARGET_LIGHT_OIL_HEADER,
                TARGET_PETROLEUM_GAS_HEADER,
                TARGET_LUBRICANT_HEADER,
                TARGET_SOLID_FUEL_HEADER
            ]
    
            # Validating column headers
            for header in headers:
                if header not in row:
                    print(f'Expected column: ${header}')
    
                    return None
    
            states.append(_parse_csv_row(row))

            for row in reader:
                states.append(_parse_csv_row(row))

            return states
    except (data.OilDataOutOfRange, OSError) as err:
        print(err)
    except StopIteration:
        print('CSV file must contain rows')

    return None

def get_initial_states(args: Namespace) -> Optional[list[data.OilData]]:
    if args.file:
        states = parse_csv(args.file, encoding='utf-8')
    else:
        states = [
            data.OilData(
                data.OilDataRecord(
                    heavy_oil = 12500,
                    light_oil = 12500,
                    petroleum_gas = 12500,
                    lubricant = 12500,
                    solid_fuel = 1200
                ),
                current=data.OilDataRecord(
                    heavy_oil = 0,
                    light_oil = 0,
                    petroleum_gas = 0,
                    lubricant = 0,
                    solid_fuel = 0
                )
            )
        ]

    return states

def validate_non_interactive_args(args: Namespace) -> bool:
    if not args.interactive:
        missing_args = []
        required_args = ['algorithm']

        for arg in required_args:
            if getattr(args, arg) is None:
                missing_args.append(arg)

        if missing_args:
            print(f'Required arguments: {', '.join(missing_args)}')

            return False

    return True

def get_args() -> Optional[ProgramArgs]:
    parser = _create_arg_parser()
    args = parser.parse_args()

    # Displays help and exits
    if args.help:
        parser.print_help()

        return None

    # Enables interactivity when no args specified (Not designed for REPLs)
    if len(sys.argv) <= 1:
        args.interactive = True

    # Performs non-interactive validation
    if not validate_non_interactive_args(args):
        return None

    # Toggling runtime cap
    if args.timeout is None:
        max_ticks = get_max_ticks()
    elif args.timeout < 0:
        print('Timeout must be at least 1, or 0 to disable.')

        return None
    elif args.timeout == 0:
        max_ticks = inf
    else:
        max_ticks = args.timeout

    # Reading initial states from file
    initial_states = get_initial_states(args)

    if initial_states is None:
        return None

    # 
    alg = get_algorithm() if args.algorithm is None else ALGORITHMS[args.algorithm].function
    out_format: OutputFormat = 'json' if args.json else None

    return ProgramArgs(
        algorithm=alg,
        max_ticks=max_ticks,
        format=out_format,
        initial_states=initial_states
    )

def print_stats(stats: list[Stats], format: OutputFormat) -> None:
    match (format):
        case 'json':
            _print_json_stats(stats)
        case _:
            _print_text_stats(stats)

def main(args: ProgramArgs) -> None:
    stats: list[Stats] = []

    for state in args.initial_states:
        sim = simulation.Simulator(args.algorithm, data=state)
        i = 0
        timed_out = False

        while sim.tick() and not timed_out:
            i += 1
            timed_out = i >= args.max_ticks

        stats.append(aggregate_stats(i, sim, timed_out))

    print_stats(stats, args.format)
