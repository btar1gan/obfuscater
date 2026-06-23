from __future__ import annotations

import hashlib
import json
import re

from faker import Faker


class Obfuscator:
    def __init__(self, load_map: str | None = None,
                 deterministic: bool = False, consistent: bool = False) -> None:
        self.consistent = consistent
        self.cache: dict[str, str] = {}
        self.faker = Faker()

        if load_map:
            with open(load_map, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if not isinstance(loaded, dict) or not all(
                isinstance(k, str) and isinstance(v, str) for k, v in loaded.items()
            ):
                raise ValueError(
                    f"invalid map file {load_map!r}: expected a JSON object of "
                    f"string-to-string entries"
                )
            self.cache = loaded

        self.deterministic = deterministic

    def seed_from_content(self, content: str) -> None:
        if self.deterministic:
            seed_value = int(hashlib.sha256(content.encode()).hexdigest(), 16) % (2 ** 31)
            self.faker.seed_instance(seed_value)

    @staticmethod
    def _apply_case(replacement: str, original: str) -> str:
        if original.isupper():
            return replacement.upper()
        if original.islower():
            return replacement.lower()
        if original.istitle():
            return replacement.title()

        result = []
        for i, char in enumerate(replacement):
            if i < len(original):
                if original[i].isupper():
                    result.append(char.upper())
                else:
                    result.append(char.lower())
            else:
                result.append(char.lower())
        return "".join(result)

    @staticmethod
    def _split_compound(target: str) -> list[str]:
        parts: list[str] = []
        current: list[str] = []
        for char in target:
            if char.isupper() and current and any(c.islower() for c in current):
                parts.append("".join(current))
                current = [char]
            else:
                current.append(char)
        if current:
            parts.append("".join(current))
        return parts

    def _generate_replacement(self, matched: str, target: str) -> str:
        parts = self._split_compound(target)
        if len(parts) > 1:
            first_part = parts[0]
            rest = "".join(parts[1:])
            key = first_part.lower()
            if key in self.cache:
                base = self.cache[key]
            elif self.consistent:
                base = self.faker.word()
                self.cache[key] = base
            else:
                base = self.faker.word()
            return self._apply_case(base, first_part) + rest

        key = target.lower()
        if key in self.cache:
            base = self.cache[key]
        elif self.consistent:
            base = self.faker.word()
            self.cache[key] = base
        else:
            base = self.faker.word()

        return self._apply_case(base, matched)

    def obfuscate(self, content: str, targets: list[str]) -> str:
        if not targets:
            return content  # nothing to match — return input unchanged

        self.seed_from_content(content)

        sorted_targets = sorted(targets, key=len, reverse=True)
        escaped = [re.escape(t) for t in sorted_targets]
        pattern = r"\b(" + "|".join(escaped) + r")\b"

        # Case-insensitive matching; _apply_case restores the in-text casing,
        # so `Kali` matches `kali`/`KALI`/`Kali` and the replacement follows suit.
        matcher = re.compile(pattern, re.IGNORECASE)

        def replace_match(match: re.Match) -> str:
            matched = match.group(0)         # in-text form (actual casing)
            original_text = match.group(1)
            return self._generate_replacement(matched, original_text)

        return matcher.sub(replace_match, content)

    def save_map(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.cache, f, indent=2)
