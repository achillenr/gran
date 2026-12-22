from enum import Enum, auto
from dataclasses import dataclass
from typing import Any

class TokenType(Enum):
    # Littéraux
    NUMBER = auto()
    STRING = auto()
    BOOLEAN = auto()
    NULL = auto()
    IDENTIFIER = auto()

    # Mots-clés
    VAR = auto()
    CONST = auto()
    PRINT = auto()
    IF = auto()
    ELIF = auto()
    ELSE = auto()
    WHILE = auto()
    FOR = auto()
    IN = auto()
    FN = auto()
    RETURN = auto()
    BREAK = auto()
    CONTINUE = auto()
    IMPORT = auto()
    TRY = auto()
    CATCH = auto()
    THROW = auto()
    ENTITY = auto()
    ON = auto()
    EMIT = auto()
    GRAN = auto()
    AND = auto()
    OR = auto()
    NOT = auto()

    # Opérateurs arithmétiques
    PLUS = auto()           # +
    MINUS = auto()          # -
    STAR = auto()           # *
    SLASH = auto()          # /
    PERCENT = auto()        # %

    # Opérateurs de comparaison & assignation
    EQUAL = auto()          # =
    EQUAL_EQUAL = auto()    # ==
    BANG_EQUAL = auto()     # !=
    LESS = auto()           # <
    LESS_EQUAL = auto()     # <=
    GREATER = auto()        # >
    GREATER_EQUAL = auto()  # >=
    PLUS_EQUAL = auto()     # +=
    MINUS_EQUAL = auto()    # -=
    STAR_EQUAL = auto()     # *=
    SLASH_EQUAL = auto()    # /=
    PERCENT_EQUAL = auto()  # %=
    PLUS_PLUS = auto()      # ++
    MINUS_MINUS = auto()    # --

    # Délimiteurs & Flèches
    ARROW = auto()          # =>
    LPAREN = auto()         # (
    RPAREN = auto()         # )
    LBRACKET = auto()       # [
    RBRACKET = auto()       # ]
    LBRACE = auto()         # {
    RBRACE = auto()         # }
    COLON = auto()          # :
    COMMA = auto()          # ,
    DOT = auto()            # .

    # Structure & flux
    NEWLINE = auto()
    INDENT = auto()
    DEDENT = auto()
    EOF = auto()

KEYWORDS = {
    "var": TokenType.VAR,
    "const": TokenType.CONST,
    "print": TokenType.PRINT,
    "if": TokenType.IF,
    "elif": TokenType.ELIF,
    "else": TokenType.ELSE,
    "while": TokenType.WHILE,
    "for": TokenType.FOR,
    "in": TokenType.IN,
    "fn": TokenType.FN,
    "return": TokenType.RETURN,
    "break": TokenType.BREAK,
    "continue": TokenType.CONTINUE,
    "import": TokenType.IMPORT,
    "try": TokenType.TRY,
    "catch": TokenType.CATCH,
    "throw": TokenType.THROW,
    "entity": TokenType.ENTITY,
    "on": TokenType.ON,
    "emit": TokenType.EMIT,
    "gran": TokenType.GRAN,
    "true": TokenType.BOOLEAN,
    "false": TokenType.BOOLEAN,
    "null": TokenType.NULL,
    "and": TokenType.AND,
    "or": TokenType.OR,
    "not": TokenType.NOT,
}

@dataclass
class Token:
    type: TokenType
    value: Any
    line: int
    column: int

    def __repr__(self) -> str:
        return f"Token({self.type.name}, {repr(self.value)}, L{self.line}:C{self.column})"
