
from dataclasses import asdict, dataclass
from typing import Optional


@dataclass
class SyntaxDiagnostic:
    code: str
    message: str
    line: int
    column: int
    end_line: int
    end_column: int
    start_offset: int
    end_offset: int
    found_type: str
    found_lexeme: str
    expected: list[str]
    suggestion: Optional[str] = None
    severity: str = "error"
    phase: str = "syntax"
    filename: str = "untitled.kemi"

    def to_dict(self):
        return asdict(self)


class SyntaxFailure(Exception):
    def __init__(self, diagnostic: SyntaxDiagnostic):
        super().__init__(diagnostic.message)
        self.diagnostic = diagnostic
