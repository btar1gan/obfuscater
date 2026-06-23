from __future__ import annotations

import argparse
import json
import os

from .obfuscator import Obfuscator


def parse_targets(target_str: str) -> list[str]:
    if not target_str:
        return []

    if os.path.isfile(target_str):
        with open(target_str, "r", encoding="utf-8") as f:
            content = f.read()
        targets = []
        for line in content.split("\n"):
            for part in line.split(","):
                part = part.strip()
                if part:
                    targets.append(part)
        return targets

    if "," in target_str:
        return [t.strip() for t in target_str.split(",") if t.strip()]

    return [target_str]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Obfuscate text by replacing target words with generated English words."
    )
    parser.add_argument("input", help="Input text file")
    parser.add_argument("-o", "--output",
                        help="Output file (default: obfuscated_<input>)")
    parser.add_argument("-t", "--targets",
                        help="Targets: comma-separated (id,co), file path, or single word")
    parser.add_argument("-c", "--consistent", action="store_true",
                        help="Same target always gets the same replacement word")
    parser.add_argument("-d", "--deterministic", action="store_true",
                        help="Same input produces same output across runs")
    parser.add_argument("--save-map",
                        help="Export word mapping to JSON file for reuse")
    parser.add_argument("--load-map",
                        help="Import word mapping from a previous run "
                             "(its keys are used as targets when -t is omitted)")

    args = parser.parse_args()

    if not args.targets and not args.load_map:
        parser.error("provide targets with -t, or --load-map to reuse a saved mapping")

    # Read input
    try:
        with open(args.input, "r", encoding="utf-8") as f:
            content = f.read()
    except FileNotFoundError:
        parser.error(f"input file not found: {args.input!r}")
    except IsADirectoryError:
        parser.error(f"input path is a directory: {args.input!r}")
    except PermissionError:
        parser.error(f"cannot read input file: {args.input!r}")
    except UnicodeDecodeError:
        parser.error(f"input file is not valid UTF-8 text: {args.input!r}")

    # Build obfuscator (loads + validates the map)
    try:
        obf = Obfuscator(
            load_map=args.load_map,
            deterministic=args.deterministic,
            consistent=args.consistent,
        )
    except FileNotFoundError:
        parser.error(f"map file not found: {args.load_map!r}")
    except json.JSONDecodeError as e:
        parser.error(f"map file is not valid JSON ({args.load_map!r}): {e}")
    except ValueError as e:
        parser.error(str(e))

    # Resolve targets: explicit -t wins; otherwise use the map's keys
    if args.targets:
        try:
            targets = parse_targets(args.targets)
        except OSError as e:
            parser.error(f"cannot read targets file {args.targets!r}: {e}")
        if not targets:
            parser.error("no valid targets found")
    else:
        targets = list(obf.cache.keys())
        if not targets:
            parser.error(f"--load-map file is empty: {args.load_map!r}")

    result = obf.obfuscate(content, targets)

    if args.output:
        output_path = args.output
    else:
        dir_name = os.path.dirname(args.input)
        base_name = os.path.basename(args.input)
        output_path = os.path.join(dir_name, f"obfuscated_{base_name}")

    try:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(result)
    except OSError as e:
        parser.error(f"cannot write output {output_path!r}: {e}")

    if args.save_map:
        try:
            obf.save_map(args.save_map)
        except OSError as e:
            parser.error(f"cannot write map {args.save_map!r}: {e}")

    print(output_path)


if __name__ == "__main__":
    main()
