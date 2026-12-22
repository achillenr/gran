from typing import List
from gran.tokens import Token, TokenType, KEYWORDS

class LexerError(Exception):
    def __init__(self, message: str, line: int, column: int, source: str = None):
        self.message = message
        self.line = line
        self.column = column
        self.source = source
        msg = f"[Ligne {line}, Col {column}] Erreur lexicale: {message}"
        if source:
            lines = source.splitlines()
            line_idx = line - 1
            if 0 <= line_idx < len(lines):
                src_line = lines[line_idx]
                prefix = f"  {line} | "
                caret = " " * len(prefix) + " " * max(0, column - 1) + "^"
                msg = f"{msg}\n{prefix}{src_line}\n{caret}"
        super().__init__(msg)


class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.line = 1
        self.column = 1
        self.tokens: List[Token] = []
        self.indent_stack = [0]
        self.paren_depth = 0

    def _error(self, message: str, line: int, column: int):
        raise LexerError(message, line, column, source=self.source)

    def peek(self, offset: int = 0) -> str:
        idx = self.pos + offset
        if idx < len(self.source):
            return self.source[idx]
        return '\0'

    def advance(self) -> str:
        ch = self.peek()
        self.pos += 1
        if ch == '\n':
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    def match(self, expected: str) -> bool:
        if self.peek() == expected:
            self.advance()
            return True
        return False

    def tokenize(self) -> List[Token]:
        at_line_start = True

        while self.pos < len(self.source):
            # Gestion de l'indentation en tout début de ligne
            if at_line_start:
                indent = 0
                while self.peek() in (' ', '\t'):
                    c = self.advance()
                    indent += 4 if c == '\t' else 1

                # Ligne vide (CR / LF)
                if self.peek() == '\r':
                    self.advance()
                if self.peek() == '\n':
                    self.advance()
                    # Reste at_line_start = True pour la ligne suivante
                    continue

                # Ligne de commentaire seule
                if self.peek() == '/' and self.peek(1) == '/':
                    self._skip_to_newline()
                    if self.peek() == '\r':
                        self.advance()
                    if self.peek() == '\n':
                        self.advance()
                    continue

                if self.pos >= len(self.source):
                    break

                # Ajustement de la pile d'indentation (hors parenthèses / crochets)
                if self.paren_depth == 0:
                    current_indent = self.indent_stack[-1]
                    if indent > current_indent:
                        self.indent_stack.append(indent)
                        self.tokens.append(Token(TokenType.INDENT, indent, self.line, self.column))
                    elif indent < current_indent:
                        while len(self.indent_stack) > 1 and indent < self.indent_stack[-1]:
                            self.indent_stack.pop()
                            self.tokens.append(Token(TokenType.DEDENT, self.indent_stack[-1], self.line, self.column))
                        if indent != self.indent_stack[-1]:
                            self._error(f"Indentation incohérente (espaces: {indent})", self.line, self.column)

                at_line_start = False
                continue

            ch = self.peek()

            # Espaces inline
            if ch in (' ', '\t', '\r'):
                self.advance()
                continue

            # Saut de ligne
            if ch == '\n':
                line_num = self.line
                col_num = self.column
                self.advance()
                if self.paren_depth == 0:
                    # Éviter les doublons de NEWLINE
                    if self.tokens and self.tokens[-1].type != TokenType.NEWLINE:
                        self.tokens.append(Token(TokenType.NEWLINE, '\n', line_num, col_num))
                at_line_start = True
                continue

            # Commentaires // en milieu de ligne
            if ch == '/' and self.peek(1) == '/':
                self._skip_to_newline()
                continue

            # Nombres (entiers ou décimaux)
            if ch.isdigit():
                self.tokens.append(self._read_number())
                continue

            # Chaînes de caractères ("..." ou '...')
            if ch in ('"', "'"):
                self.tokens.append(self._read_string(ch))
                continue

            # Identifiants et mots-clés
            if ch.isalpha() or ch in ('_', '$'):
                self.tokens.append(self._read_identifier())
                continue

            # Opérateurs et délimiteurs
            start_line = self.line
            start_col = self.column

            if ch == '=':
                self.advance()
                if self.match('='):
                    self.tokens.append(Token(TokenType.EQUAL_EQUAL, '==', start_line, start_col))
                elif self.match('>'):
                    self.tokens.append(Token(TokenType.ARROW, '=>', start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.EQUAL, '=', start_line, start_col))
            elif ch == '!':
                self.advance()
                if self.match('='):
                    self.tokens.append(Token(TokenType.BANG_EQUAL, '!=', start_line, start_col))
                else:
                    self._error("Caractère '!' inattendu (utilisez '!=' ou le mot-clé 'not')", start_line, start_col)
            elif ch == '<':
                self.advance()
                if self.match('='):
                    self.tokens.append(Token(TokenType.LESS_EQUAL, '<=', start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.LESS, '<', start_line, start_col))
            elif ch == '>':
                self.advance()
                if self.match('='):
                    self.tokens.append(Token(TokenType.GREATER_EQUAL, '>=', start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.GREATER, '>', start_line, start_col))
            elif ch == '+':
                self.advance()
                if self.match('='):
                    self.tokens.append(Token(TokenType.PLUS_EQUAL, '+=', start_line, start_col))
                elif self.match('+'):
                    self.tokens.append(Token(TokenType.PLUS_PLUS, '++', start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.PLUS, '+', start_line, start_col))
            elif ch == '-':
                self.advance()
                if self.match('='):
                    self.tokens.append(Token(TokenType.MINUS_EQUAL, '-=', start_line, start_col))
                elif self.match('-'):
                    self.tokens.append(Token(TokenType.MINUS_MINUS, '--', start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.MINUS, '-', start_line, start_col))
            elif ch == '*':
                self.advance()
                if self.match('='):
                    self.tokens.append(Token(TokenType.STAR_EQUAL, '*=', start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.STAR, '*', start_line, start_col))
            elif ch == '/':
                self.advance()
                if self.match('='):
                    self.tokens.append(Token(TokenType.SLASH_EQUAL, '/=', start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.SLASH, '/', start_line, start_col))
            elif ch == '%':
                self.advance()
                if self.match('='):
                    self.tokens.append(Token(TokenType.PERCENT_EQUAL, '%=', start_line, start_col))
                else:
                    self.tokens.append(Token(TokenType.PERCENT, '%', start_line, start_col))
            elif ch == '(':
                self.advance()
                self.paren_depth += 1
                self.tokens.append(Token(TokenType.LPAREN, '(', start_line, start_col))
            elif ch == ')':
                self.advance()
                self.paren_depth = max(0, self.paren_depth - 1)
                self.tokens.append(Token(TokenType.RPAREN, ')', start_line, start_col))
            elif ch == '[':
                self.advance()
                self.paren_depth += 1
                self.tokens.append(Token(TokenType.LBRACKET, '[', start_line, start_col))
            elif ch == ']':
                self.advance()
                self.paren_depth = max(0, self.paren_depth - 1)
                self.tokens.append(Token(TokenType.RBRACKET, ']', start_line, start_col))
            elif ch == '{':
                self.advance()
                self.paren_depth += 1
                self.tokens.append(Token(TokenType.LBRACE, '{', start_line, start_col))
            elif ch == '}':
                self.advance()
                self.paren_depth = max(0, self.paren_depth - 1)
                self.tokens.append(Token(TokenType.RBRACE, '}', start_line, start_col))
            elif ch == ':':
                self.advance()
                self.tokens.append(Token(TokenType.COLON, ':', start_line, start_col))
            elif ch == ',':
                self.advance()
                self.tokens.append(Token(TokenType.COMMA, ',', start_line, start_col))
            elif ch == '.':
                self.advance()
                self.tokens.append(Token(TokenType.DOT, '.', start_line, start_col))
            else:
                unknown = self.advance()
                self._error(f"Caractère non reconnu : '{unknown}'", start_line, start_col)

        # Dédenter tout ce qui reste à la fin du fichier
        if self.tokens and self.tokens[-1].type != TokenType.NEWLINE:
            self.tokens.append(Token(TokenType.NEWLINE, '\n', self.line, self.column))

        while len(self.indent_stack) > 1:
            self.indent_stack.pop()
            self.tokens.append(Token(TokenType.DEDENT, self.indent_stack[-1], self.line, self.column))

        self.tokens.append(Token(TokenType.EOF, None, self.line, self.column))
        return self.tokens

    def _skip_to_newline(self):
        while self.peek() not in ('\r', '\n', '\0'):
            self.advance()

    def _read_number(self) -> Token:
        start_line = self.line
        start_col = self.column
        chars = []
        is_float = False

        while self.peek().isdigit():
            chars.append(self.advance())

        if self.peek() == '.' and self.peek(1).isdigit():
            is_float = True
            chars.append(self.advance()) # '.'
            while self.peek().isdigit():
                chars.append(self.advance())

        num_str = "".join(chars)
        val = float(num_str) if is_float else int(num_str)
        return Token(TokenType.NUMBER, val, start_line, start_col)

    def _read_string(self, quote: str) -> Token:
        start_line = self.line
        start_col = self.column
        self.advance() # consomme le guillemet ouvrant
        chars = []

        while self.peek() != quote and self.peek() != '\0':
            if self.peek() == '\\':
                self.advance()
                escaped = self.advance()
                if escaped == 'n':
                    chars.append('\n')
                elif escaped == 'r':
                    chars.append('\r')
                elif escaped == 't':
                    chars.append('\t')
                elif escaped == '\\':
                    chars.append('\\')
                elif escaped in ('"', "'"):
                    chars.append(escaped)
                else:
                    chars.append(escaped)
            else:
                chars.append(self.advance())

        if self.peek() == '\0':
            self._error("Chaîne de caractères non fermée", start_line, start_col)

        self.advance() # consomme le guillemet fermant
        return Token(TokenType.STRING, "".join(chars), start_line, start_col)

    def _read_identifier(self) -> Token:
        start_line = self.line
        start_col = self.column
        chars = []

        while self.peek().isalnum() or self.peek() in ('_', '$'):
            chars.append(self.advance())

        if self.peek() == '?':
            chars.append(self.advance())

        ident = "".join(chars)
        if ident in KEYWORDS:
            tok_type = KEYWORDS[ident]
            val = True if ident == "true" else False if ident == "false" else ident
            return Token(tok_type, val, start_line, start_col)

        return Token(TokenType.IDENTIFIER, ident, start_line, start_col)
