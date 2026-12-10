
"""KemiLang control-flow grammar: R3, R13, and R14."""

from .parse_tree import branch, optional, repetition


class ControlFlowRules:
    """Parse blocks, conditionals, and repeat-until loops."""

    # R3: <block> = LBRACE_DL { <statement> } RBRACE_DL
    def parse_block(self):
        opening = self.take(
            "LBRACE_DL",
            context="block",
        )

        statements = []

        while self.current() not in ("RBRACE_DL", "EOF"):
            statements.append([
                self.parse_statement()
            ])

        closing = self.take(
            "RBRACE_DL",
            context="block",
        )

        return branch(
            "block", "R3",
            opening,
            repetition("R3.statements", statements),
            closing,
        )

    # R13: when (expression) block [otherwise block]
    def parse_conditional_stmt(self):
        when_keyword = self.take("WHEN_COND")

        opening = self.take(
            "LPAREN_DL",
            context="when condition",
        )

        condition = self.parse_expression()

        closing = self.take(
            "RPAREN_DL",
            context="when condition",
        )

        then_block = self.parse_block()

        if self.current() == "OTHWS_COND":
            otherwise_part = optional(
                "R13.otherwise",
                [
                    self.take("OTHWS_COND"),
                    self.parse_block(),
                ],
            )
        else:
            otherwise_part = optional("R13.otherwise")

        return branch(
            "conditional_stmt", "R13",
            when_keyword,
            opening,
            condition,
            closing,
            then_block,
            otherwise_part,
        )

    # R14: repeat block until (expression);
    def parse_repeat_stmt(self):
        repeat_keyword = self.take("REP_LOOP")

        body = self.parse_block()

        until_keyword = self.take(
            "UNT_LOOP",
            context="repeat loop",
        )

        opening = self.take(
            "LPAREN_DL",
            context="until condition",
        )

        condition = self.parse_expression()

        closing = self.take(
            "RPAREN_DL",
            context="until condition",
        )

        semicolon = self.take(
            "SEMICOL_DL",
            context="repeat loop",
        )

        return branch(
            "repeat_stmt", "R14",
            repeat_keyword,
            body,
            until_keyword,
            opening,
            condition,
            closing,
            semicolon,
        )
