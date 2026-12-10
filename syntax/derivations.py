
"""Complete leftmost and rightmost derivations for KemiLang."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DerivationStep:
    """One expansion in a formal grammar derivation."""

    number: int
    rule: str
    expanded: str | None
    replacement: tuple[str, ...]
    sentential_form: tuple[str, ...]


def _label(node):
    """Get a grammar symbol or lexer terminal name."""
    if node.token is not None:
        return node.token.type

    return node.symbol


def _production_name(node):
    """Identify the production selected by a grammar node."""
    if node.rule == "option":
        return (
            "option-present"
            if node.children
            else "option-epsilon"
        )

    return node.rule


def derive(tree, direction="leftmost", max_steps=10000):
    """
    Generate every production expansion from a full parse tree.

    Each step replaces exactly one nonterminal.
    Optional and repetition helpers explicitly expand to ε.
    """

    if direction not in ("leftmost", "rightmost"):
        raise ValueError(
            "direction must be 'leftmost' or 'rightmost'"
        )

    if tree.symbol != "<program>" or tree.token is not None:
        raise ValueError(
            "Derivation must begin at <program>"
        )

    if max_steps < 1:
        raise ValueError("max_steps must be positive")

    # A sentential form starts with the grammar's start symbol.
    sequence = [tree]

    yield DerivationStep(
        number=0,
        rule="START",
        expanded=None,
        replacement=(),
        sentential_form=("<program>",),
    )

    count = 0

    while True:
        # Identify all remaining nonterminal positions.
        open_positions = [
            index
            for index, node in enumerate(sequence)
            if node.token is None
        ]

        # Only terminals remain: the derivation is complete.
        if not open_positions:
            return

        if count >= max_steps:
            raise ValueError(
                "Derivation exceeded max_steps. "
                "Use a smaller program or raise the limit."
            )

        # Choose exactly one nonterminal.
        if direction == "leftmost":
            index = open_positions[0]
        else:
            index = open_positions[-1]

        node = sequence[index]
        children = node.children

        # Apply the chosen production.
        # An empty child list represents ε.
        sequence[index:index + 1] = children

        count += 1

        yield DerivationStep(
            number=count,
            rule=_production_name(node),
            expanded=node.symbol,
            replacement=tuple(
                _label(child) for child in children
            ),
            sentential_form=tuple(
                _label(item) for item in sequence
            ),
        )


def format_derivation(steps):
    """Display every derivation step without omissions."""
    lines = []

    for step in steps:
        form = (
            " ".join(step.sentential_form)
            if step.sentential_form
            else "ε"
        )

        if step.number == 0:
            lines.append(f"0. {form}")
            continue

        replacement = (
            " ".join(step.replacement)
            if step.replacement
            else "ε"
        )

        lines.append(
            f"{step.number}. [{step.rule}] "
            f"{step.expanded} → {replacement}"
        )
        lines.append(f"   ⇒ {form}")

    return "\n".join(lines)


def terminal_tokens(tree):
    """Yield the original lexer tokens in parse-tree order."""
    if tree.token is not None:
        yield tree.token
    else:
        for child in tree.children:
            yield from terminal_tokens(child)
