
"""Complete leftmost and rightmost derivations for KemiLang."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DerivationStep:
    """One formal grammar expansion."""

    number: int
    rule: str
    expanded: str | None
    replacement: tuple[str, ...]
    sentential_form: tuple[str, ...]

    # Source lines associated with the expanded grammar node.
    source_line: int | None = None
    source_end_line: int | None = None


def _label(node):
    if node.token is not None:
        return node.token.type
    return node.symbol


def _production_name(node):
    if node.rule == "option":
        return (
            "option-present"
            if node.children
            else "option-epsilon"
        )
    return node.rule


def _source_spans(tree):
    """Calculate source line ranges for all grammar nodes."""
    spans = {}

    def visit(node):
        if node.token is not None:
            line = node.token.line
            end_line = node.token.end_line or line
            span = (line, end_line)

        else:
            children = [visit(child) for child in node.children]
            known = [
                item for item in children
                if item[0] is not None
            ]

            if known:
                span = (
                    min(item[0] for item in known),
                    max(item[1] for item in known),
                )
            else:
                # An epsilon expansion has no source tokens.
                span = (None, None)

        spans[id(node)] = span
        return span

    visit(tree)
    return spans


def derive(tree, direction="leftmost", max_steps=10000):
    """Generate every leftmost or rightmost grammar expansion."""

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

    spans = _source_spans(tree)
    start_line, end_line = spans[id(tree)]

    sequence = [tree]

    yield DerivationStep(
        number=0,
        rule="START",
        expanded=None,
        replacement=(),
        sentential_form=("<program>",),
        source_line=start_line,
        source_end_line=end_line,
    )

    count = 0

    while True:
        open_positions = [
            index
            for index, node in enumerate(sequence)
            if node.token is None
        ]

        if not open_positions:
            return

        if count >= max_steps:
            raise ValueError(
                "Derivation exceeded max_steps. "
                "Use a smaller program or raise the limit."
            )

        index = (
            open_positions[0]
            if direction == "leftmost"
            else open_positions[-1]
        )

        node = sequence[index]
        children = node.children

        source_line, source_end_line = spans[id(node)]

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
            source_line=source_line,
            source_end_line=source_end_line,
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
    """Yield original lexer tokens in parse-tree order."""
    if tree.token is not None:
        yield tree.token
    else:
        for child in tree.children:
            yield from terminal_tokens(child)
