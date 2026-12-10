
"""Full grammar parse tree for KemiLang."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class TreeNode:
    symbol: str
    children: list["TreeNode"] = field(default_factory=list)
    rule: str = ""
    token: Any = None

    @property
    def nonterminal(self) -> bool:
        return (
            self.symbol.startswith("<")
            and self.symbol.endswith(">")
        )

    def to_dict(self) -> dict:
        data = {
            "symbol": self.symbol,
            "rule": self.rule,
        }

        if self.token is not None:
            data.update({
                "lexeme": self.token.lexeme,
                "line": self.token.line,
                "column": self.token.col,
                "start_offset": self.token.pos,
                "end_offset": (
                    self.token.pos + len(self.token.lexeme)
                ),
            })
        else:
            data["children"] = [
                child.to_dict()
                for child in self.children
            ]

        return data


def terminal(token) -> TreeNode:
    return TreeNode(
        symbol=token.type,
        token=token,
    )


def branch(name: str, rule: str, *children) -> TreeNode:
    return TreeNode(
        symbol=f"<{name}>",
        children=list(children),
        rule=rule,
    )


def optional(name: str, children=None) -> TreeNode:
    return branch(
        name,
        "option",
        *(children or []),
    )


def repetition(name: str, occurrences: list) -> TreeNode:
    tail = branch(name, "repeat-epsilon")

    for occurrence in reversed(occurrences):
        tail = branch(
            name,
            "repeat-next",
            *occurrence,
            tail,
        )

    return tail


def render_tree(node: TreeNode, indent=0) -> str:
    prefix = "  " * indent

    if node.token is not None:
        return (
            f"{prefix}{node.symbol} "
            f"{node.token.lexeme!r}"
        )

    heading = node.symbol

    if node.rule:
        heading += f" [{node.rule}]"

    if not node.children:
        return f"{prefix}{heading} -> ε"

    lines = [prefix + heading]

    for child in node.children:
        lines.append(render_tree(child, indent + 1))

    return "\n".join(lines)
