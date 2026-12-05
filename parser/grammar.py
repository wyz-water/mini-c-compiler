import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Production:
    id: int
    lhs: str
    rhs: tuple[str, ...]


@dataclass(frozen=True)
class Grammar:
    start: str
    productions: tuple[Production, ...]
    nonterminals: frozenset[str]
    terminals: frozenset[str]

    @classmethod
    def from_json(cls, path: str | Path) -> "Grammar":
        """Load a grammar; an empty RHS represents ε."""
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Grammar must be a JSON object")

        start = data.get("start")
        if not isinstance(start, str) or not start:
            raise ValueError("start must be a non-empty string")

        entries = data.get("productions")
        if not isinstance(entries, list):
            raise ValueError("productions must be a list")

        productions = []
        ids = set()
        for index, entry in enumerate(entries):
            field = f"productions[{index}]"
            if not isinstance(entry, dict):
                raise ValueError(f"{field} must be a JSON object")

            production_id = entry.get("id")
            if type(production_id) is not int:
                raise ValueError(f"{field}.id must be an integer")
            if production_id in ids:
                raise ValueError(f"Duplicate production id: {production_id}")

            lhs = entry.get("lhs")
            if not isinstance(lhs, str) or not lhs:
                raise ValueError(f"{field}.lhs must be a non-empty string")

            rhs = entry.get("rhs")
            if not isinstance(rhs, list):
                raise ValueError(f"{field}.rhs must be a list")
            if any(not isinstance(symbol, str) or not symbol for symbol in rhs):
                raise ValueError(f"{field}.rhs must contain only non-empty strings")

            ids.add(production_id)
            productions.append(Production(production_id, lhs, tuple(rhs)))

        nonterminals = frozenset(production.lhs for production in productions)
        if start not in nonterminals:
            raise ValueError(f"Undefined start symbol: {start!r}")

        terminals = frozenset(
            symbol for production in productions for symbol in production.rhs
        ) - nonterminals
        return cls(start, tuple(productions), nonterminals, terminals)
