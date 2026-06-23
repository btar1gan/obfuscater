# obfuscater

Obfuscate text by replacing target words with generated English words.
Preserves case patterns and numbers. Supports cross-file consistent
mapping for multi-file projects like Android smali obfuscation.

## Install

```bash
pip install obfuscater
```

Or from source:

```bash
git clone https://github.com/redops/obfuscater
cd obfuscater
pip install .
```

## Usage

```bash
# Replace one or more target words (matching is case-insensitive)
obfuscater file.txt -t id,co

# Replace a single target
obfuscater file.txt -t Widget

# Targets from a file (auto-detected)
obfuscater file.txt -t targets.txt

# Consistent mapping within a file
obfuscater file.txt -t Widget -c

# Cross-file consistency: save the map, then reuse it.
# On the second run --load-map supplies the targets (its keys), so -t is optional.
obfuscater file1.txt -t Widget -c --save-map map.json
obfuscater file2.txt --load-map map.json

# Deterministic (same input → same output)
obfuscater file.txt -t id,co -d

# Custom output path
obfuscater input.txt -t id,co -o output.txt
```

## CLI Reference

| Argument             | Description                                  |
|----------------------|----------------------------------------------|
| `input`              | Input text file                              |
| `-o, --output`       | Output file (default: `obfuscated_<input>`)  |
| `-t, --targets`      | Comma-separated list, file path, or single word |
| `-c, --consistent`   | Same target always gets the same replacement |
| `-d, --deterministic`| Same input produces same output across runs  |
| `--save-map FILE`    | Export word mapping as JSON                  |
| `--load-map FILE`    | Import word mapping from a previous run      |

## Features

- **Case preservation** — `KALI → LONDON`, `Kali → London`, `kali → london`
- **Number preservation** — digits outside targets stay untouched
- **Word-boundary matching** — `/id/` matches, `invalid` doesn't
- **Compound-target support** — `KaliAPI` → `StepAPI` (only the first segment is replaced, suffix preserved)
- **Cross-file consistency** — export/import mappings as JSON
- **Flexible target input** — inline comma list, or file (one per line or comma-separated)
- **Deterministic mode** — seeded from content hash for reproducible builds

## Example

```bash
$ echo "classes/id/co/com/example/app/BaseActivity" > aaa.txt
$ obfuscater aaa.txt -t id,co
obfuscated_aaa.txt
$ cat obfuscated_aaa.txt
classes/bed/situation/com/example/app/BaseActivity

$ echo "module/Widget/co/module/Widget/co" > w.txt
$ obfuscater w.txt -t Widget -c --save-map map.json
obfuscated_w.txt
$ cat map.json
{ "widget": "avoid" }

# Reuse the map on another file — targets come from the map's keys (no -t needed).
# Matching is case-insensitive; the replacement follows the in-text casing.
$ echo "module/provider/Widget" > b.txt
$ obfuscater b.txt --load-map map.json
obfuscated_b.txt
$ cat obfuscated_b.txt
module/provider/Avoid
```

## Compound Targets

When a target contains internal case transitions (camelCase), only the
first segment is replaced. The suffix is preserved:

```bash
$ echo '<script src="/WidgetAPI/lib.js">...</script>' > x.txt
$ obfuscater x.txt -t WidgetAPI -c
$ cat obfuscated_x.txt
<script src="/StepAPI/lib.js">...</script>
```

| Input          | Target         | Output          |
|----------------|----------------|-----------------|
| `WidgetAPI`    | `WidgetAPI`    | `StepAPI`       |
| `BaseActivity` | `BaseActivity` | `CourtActivity` |
| `Widget`       | `Widget`       | `Common`        |

The cache key is the first segment lowercased, so consistency is
maintained across files when using `-c` or `--load-map`/`--save-map`.

## Requirements

- Python 3.8+
- Faker (auto-installed)

## Development

```bash
pip install -e '.[dev]'
pytest
```

## License

MIT
