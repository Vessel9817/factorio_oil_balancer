#!/usr/bin/python3
    
from .cli import main, get_args

if __name__ == '__main__':
    args = get_args()

    if args is not None:
        main(args)
