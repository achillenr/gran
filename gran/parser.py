from typing import List, Optional
from gran.tokens import Token, TokenType
from gran.lexer import Lexer
from gran.ast_nodes import (
    ASTNode, Program, Stmt, VarDecl, ConstDecl, AssignStmt, PrintStmt, ExprStmt,
    IfStmt, WhileStmt, ForInStmt, EntityDecl, OnStmt, EmitStmt, GranMainStmt, Block,
    FnDecl, ReturnStmt, BreakStmt, ContinueStmt, ImportStmt, TryCatchStmt, ThrowStmt,
    Expr, Literal, Identifier, BinaryOp, UnaryOp, ListLiteral,
    MemberAccess, IndexAccess, SliceExpr, MapLiteral, NamedArg, CallExpr, ArrowFunc
)

class ParserError(Exception):
    def __init__(self, message: str, token: Token, source: str = None):
        self.message = message
        self.token = token
        self.source = source
        line = token.line if token else 1
        col = token.column if token else 1
        msg = f"[Ligne {line}, Col {col}] Erreur syntaxique: {message}"
        if source:
            lines = source.splitlines()
            line_idx = line - 1
            if 0 <= line_idx < len(lines):
                src_line = lines[line_idx]
                prefix = f"  {line} | "
                caret = " " * len(prefix) + " " * max(0, col - 1) + "^"
                msg = f"{msg}\n{prefix}{src_line}\n{caret}"
        super().__init__(msg)

class Parser:
    def __init__(self, tokens: List[Token], source: Optional[str] = None):
        self.tokens = tokens
        self.source = source
        self.pos = 0

    def _error(self, message: str, token: Optional[Token] = None):
        tok = token if token is not None else self.current()
        raise ParserError(message, tok, source=self.source)


    def peek(self, offset: int = 0) -> Token:
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

    def current(self) -> Token:
        return self.peek()

    def is_at_end(self) -> bool:
        return self.current().type == TokenType.EOF

    def advance(self) -> Token:
        tok = self.current()
        if not self.is_at_end():
            self.pos += 1
        return tok

    def check(self, token_type: TokenType) -> bool:
        if self.is_at_end():
            return False
        return self.current().type == token_type

    def match(self, *token_types: TokenType) -> bool:
        for t in token_types:
            if self.check(t):
                self.advance()
                return True
        return False

    def consume(self, token_type: TokenType, message: str) -> Token:
        if self.check(token_type):
            return self.advance()
        self._error(message)

    def skip_newlines(self):
        while self.match(TokenType.NEWLINE):
            pass

    # --- PARSING DU PROGRAMME ---

    def parse(self) -> Program:
        statements: List[Stmt] = []
        self.skip_newlines()

        while not self.is_at_end():
            stmt = self.parse_statement()
            if stmt:
                statements.append(stmt)
            self.skip_newlines()

        return Program(statements=statements)

    # --- STATEMENTS ---

    def parse_statement(self) -> Optional[Stmt]:
        self.skip_newlines()
        if self.is_at_end():
            return None

        if self.match(TokenType.VAR):
            return self.parse_var_decl()

        if self.match(TokenType.CONST):
            return self.parse_const_decl()

        if self.match(TokenType.PRINT):
            return self.parse_print_stmt()

        if self.match(TokenType.IF):
            return self.parse_if_stmt()

        if self.match(TokenType.WHILE):
            return self.parse_while_stmt()

        if self.match(TokenType.FOR):
            return self.parse_for_in_stmt()

        if self.match(TokenType.FN):
            return self.parse_fn_decl()

        if self.match(TokenType.RETURN):
            return self.parse_return_stmt()

        if self.match(TokenType.BREAK):
            return self.parse_break_stmt()

        if self.match(TokenType.CONTINUE):
            return self.parse_continue_stmt()

        if self.match(TokenType.ENTITY):
            return self.parse_entity_decl()

        if self.match(TokenType.ON):
            return self.parse_on_stmt()

        if self.match(TokenType.EMIT):
            return self.parse_emit_stmt()

        if self.match(TokenType.GRAN):
            return self.parse_gran_main()

        if self.match(TokenType.IMPORT):
            return self.parse_import_stmt()

        if self.match(TokenType.TRY):
            return self.parse_try_catch_stmt()

        if self.match(TokenType.THROW):
            return self.parse_throw_stmt()

        # Expression ou Assignation (simple ou composée)
        expr = self.parse_expression()
        if self.match(TokenType.EQUAL):
            val = self.parse_expression()
            if not isinstance(expr, (Identifier, MemberAccess, IndexAccess)):
                self._error("Cible d'assignation invalide")
            stmt = AssignStmt(target=expr, value=val, line=expr.line)
        elif self.match(TokenType.PLUS_EQUAL, TokenType.MINUS_EQUAL, TokenType.STAR_EQUAL, TokenType.SLASH_EQUAL, TokenType.PERCENT_EQUAL):
            op_tok = self.tokens[self.pos - 1]
            op_map = {
                TokenType.PLUS_EQUAL: "+",
                TokenType.MINUS_EQUAL: "-",
                TokenType.STAR_EQUAL: "*",
                TokenType.SLASH_EQUAL: "/",
                TokenType.PERCENT_EQUAL: "%",
            }
            op = op_map[op_tok.type]
            rhs = self.parse_expression()
            if not isinstance(expr, (Identifier, MemberAccess, IndexAccess)):
                self._error("Cible d'assignation composée invalide", op_tok)
            val = BinaryOp(left=expr, op=op, right=rhs, line=expr.line)
            stmt = AssignStmt(target=expr, value=val, line=expr.line)
        elif self.match(TokenType.PLUS_PLUS):
            if not isinstance(expr, (Identifier, MemberAccess, IndexAccess)):
                self._error("Cible d'incrémentation invalide")
            val = BinaryOp(left=expr, op="+", right=Literal(value=1, line=expr.line), line=expr.line)
            stmt = AssignStmt(target=expr, value=val, line=expr.line)
        elif self.match(TokenType.MINUS_MINUS):
            if not isinstance(expr, (Identifier, MemberAccess, IndexAccess)):
                self._error("Cible de décrémentation invalide")
            val = BinaryOp(left=expr, op="-", right=Literal(value=1, line=expr.line), line=expr.line)
            stmt = AssignStmt(target=expr, value=val, line=expr.line)
        else:
            stmt = ExprStmt(expr=expr, line=expr.line)

        # Attendre un saut de ligne ou fin de fichier
        if not self.is_at_end() and not self.check(TokenType.DEDENT):
            self.match(TokenType.NEWLINE)

        return stmt

    def parse_var_decl(self) -> VarDecl:
        line = self.tokens[self.pos - 1].line
        ident_tok = self.consume(TokenType.IDENTIFIER, "Nom de variable attendu après 'var'")
        is_list = False
        if self.match(TokenType.LBRACKET):
            self.consume(TokenType.RBRACKET, "Crochet fermant ']' attendu après nom de variable '[]'")
            is_list = True

        initializer = None
        if self.match(TokenType.EQUAL):
            initializer = self.parse_expression()
        elif is_list:
            initializer = ListLiteral(elements=[], line=line)

        if not self.is_at_end() and not self.check(TokenType.DEDENT):
            self.match(TokenType.NEWLINE)

        return VarDecl(name=ident_tok.value, initializer=initializer, line=line)

    def parse_const_decl(self) -> ConstDecl:
        line = self.tokens[self.pos - 1].line
        ident_tok = self.consume(TokenType.IDENTIFIER, "Nom de constante attendu après 'const'")
        self.consume(TokenType.EQUAL, "'=' attendu après le nom de la constante")
        value = self.parse_expression()
        if not self.is_at_end() and not self.check(TokenType.DEDENT):
            self.match(TokenType.NEWLINE)
        return ConstDecl(name=ident_tok.value, value=value, line=line)

    def parse_print_stmt(self) -> PrintStmt:
        line = self.tokens[self.pos - 1].line
        args = []

        if self.match(TokenType.LPAREN):
            if not self.check(TokenType.RPAREN):
                args.append(self.parse_expression())
                while self.match(TokenType.COMMA):
                    args.append(self.parse_expression())
            self.consume(TokenType.RPAREN, "Parenthèse fermante ')' attendue après print(...)")
        else:
            # print sans parenthèses : print "Hello", x
            args.append(self.parse_expression())
            while self.match(TokenType.COMMA):
                args.append(self.parse_expression())

        if not self.is_at_end() and not self.check(TokenType.DEDENT):
            self.match(TokenType.NEWLINE)

        return PrintStmt(expressions=args, line=line)

    def parse_if_stmt(self) -> IfStmt:
        line = self.tokens[self.pos - 1].line
        condition = self.parse_expression()
        self.consume(TokenType.COLON, "':' attendu après la condition du 'if'")
        then_branch = self.parse_block_or_statement()
        else_branch = None
        self.skip_newlines()
        if self.match(TokenType.ELSE):
            if self.match(TokenType.IF):
                else_branch = self.parse_if_stmt()
            else:
                self.consume(TokenType.COLON, "':' attendu après 'else'")
                else_branch = self.parse_block_or_statement()
        elif self.match(TokenType.ELIF):
            else_branch = self.parse_if_stmt()
        return IfStmt(condition=condition, then_branch=then_branch, else_branch=else_branch, line=line)

    def parse_while_stmt(self) -> WhileStmt:
        line = self.tokens[self.pos - 1].line
        condition = self.parse_expression()
        self.consume(TokenType.COLON, "':' attendu après la condition du 'while'")
        body = self.parse_block_or_statement()
        return WhileStmt(condition=condition, body=body, line=line)

    def parse_for_in_stmt(self) -> ForInStmt:
        line = self.tokens[self.pos - 1].line
        var_tok = self.consume(TokenType.IDENTIFIER, "Nom de variable d'itération attendu après 'for'")
        self.consume(TokenType.IN, "'in' attendu après le nom de variable dans 'for'")
        collection = self.parse_expression()
        self.consume(TokenType.COLON, "':' attendu après la collection du 'for'")
        body = self.parse_block_or_statement()
        return ForInStmt(var_name=var_tok.value, collection=collection, body=body, line=line)

    def parse_entity_decl(self) -> EntityDecl:
        line = self.tokens[self.pos - 1].line
        name_tok = self.consume(TokenType.IDENTIFIER, "Nom d'entité attendu après 'entity'")
        self.consume(TokenType.COLON, "':' attendu après le nom de l'entité")
        self.skip_newlines()
        fields: List[VarDecl] = []
        if self.match(TokenType.INDENT):
            while not self.check(TokenType.DEDENT) and not self.is_at_end():
                self.skip_newlines()
                if self.check(TokenType.DEDENT):
                    break
                if self.match(TokenType.VAR):
                    fields.append(self.parse_var_decl())
                else:
                    self._error("Seules les déclarations 'var' sont attendues dans le corps d'une entité")
                self.skip_newlines()
            self.consume(TokenType.DEDENT, "Dédentation attendue à la fin de l'entité")
        return EntityDecl(name=name_tok.value, fields=fields, line=line)

    def parse_on_stmt(self) -> OnStmt:
        line = self.tokens[self.pos - 1].line
        entity_tok = self.consume(TokenType.IDENTIFIER, "Nom d'entité attendu après 'on'")
        event_tok = self.consume(TokenType.IDENTIFIER, "Nom d'événement attendu")
        params: List[str] = []
        if self.match(TokenType.LPAREN):
            if not self.check(TokenType.RPAREN):
                params.append(self.consume(TokenType.IDENTIFIER, "Nom de paramètre attendu").value)
                while self.match(TokenType.COMMA):
                    params.append(self.consume(TokenType.IDENTIFIER, "Nom de paramètre attendu").value)
            self.consume(TokenType.RPAREN, "')' attendue après les paramètres d'événement")
        self.consume(TokenType.COLON, "':' attendu après la déclaration de l'événement")
        body = self.parse_block_or_statement()
        return OnStmt(entity_name=entity_tok.value, event_name=event_tok.value, params=params, body=body, line=line)

    def parse_emit_stmt(self) -> EmitStmt:
        line = self.tokens[self.pos - 1].line
        expr = self.parse_expression()
        if isinstance(expr, CallExpr) and isinstance(expr.callee, MemberAccess):
            target = expr.callee.object
            event_name = expr.callee.member
            args = expr.args
        elif isinstance(expr, MemberAccess):
            target = expr.object
            event_name = expr.member
            args = []
        else:
            self._error("L'instruction 'emit' attend une syntaxe comme 'emit cible.evenement(args)'", self.tokens[self.pos - 1])
        if not self.is_at_end() and not self.check(TokenType.DEDENT):
            self.match(TokenType.NEWLINE)
        return EmitStmt(target=target, event_name=event_name, args=args, line=line)

    def parse_gran_main(self) -> GranMainStmt:
        line = self.tokens[self.pos - 1].line
        self.consume(TokenType.COLON, "':' attendu après 'gran'")
        body = self.parse_block_or_statement()
        return GranMainStmt(body=body, line=line)

    def parse_fn_decl(self) -> FnDecl:
        line = self.tokens[self.pos - 1].line
        name_tok = self.consume(TokenType.IDENTIFIER, "Nom de fonction attendu après 'fn'")
        params = []
        if self.match(TokenType.LPAREN):
            if not self.check(TokenType.RPAREN):
                params.append(self.consume(TokenType.IDENTIFIER, "Nom de paramètre attendu").value)
                while self.match(TokenType.COMMA):
                    params.append(self.consume(TokenType.IDENTIFIER, "Nom de paramètre attendu").value)
            self.consume(TokenType.RPAREN, "')' attendue après les paramètres de la fonction")
        self.consume(TokenType.COLON, "':' attendu après la déclaration de la fonction")
        body = self.parse_block_or_statement()
        return FnDecl(name=name_tok.value, params=params, body=body, line=line)

    def parse_return_stmt(self) -> ReturnStmt:
        line = self.tokens[self.pos - 1].line
        value = None
        if not self.check(TokenType.NEWLINE) and not self.check(TokenType.DEDENT) and not self.is_at_end():
            value = self.parse_expression()
        if not self.is_at_end() and not self.check(TokenType.DEDENT):
            self.match(TokenType.NEWLINE)
        return ReturnStmt(value=value, line=line)

    def parse_break_stmt(self) -> BreakStmt:
        line = self.tokens[self.pos - 1].line
        if not self.is_at_end() and not self.check(TokenType.DEDENT):
            self.match(TokenType.NEWLINE)
        return BreakStmt(line=line)

    def parse_continue_stmt(self) -> ContinueStmt:
        line = self.tokens[self.pos - 1].line
        if not self.is_at_end() and not self.check(TokenType.DEDENT):
            self.match(TokenType.NEWLINE)
        return ContinueStmt(line=line)

    def parse_import_stmt(self) -> ImportStmt:
        line = self.tokens[self.pos - 1].line
        if self.check(TokenType.STRING):
            path_tok = self.advance()
            path = path_tok.value
        elif self.check(TokenType.IDENTIFIER):
            path_tok = self.advance()
            path = path_tok.value
        else:
            self._error("Chemin ou nom de module attendu apres 'import' (ex: import \"math.gran\" ou import math)")
        if not self.is_at_end() and not self.check(TokenType.DEDENT):
            self.match(TokenType.NEWLINE)
        return ImportStmt(path=path, line=line)

    def parse_try_catch_stmt(self) -> TryCatchStmt:
        line = self.tokens[self.pos - 1].line
        if self.match(TokenType.COLON):
            pass
        try_body = self.parse_block_or_statement()
        self.skip_newlines()
        self.consume(TokenType.CATCH, "'catch' attendu apres le bloc 'try'")

        error_var = None
        if self.match(TokenType.LPAREN):
            if self.check(TokenType.IDENTIFIER):
                error_var = self.advance().value
            self.consume(TokenType.RPAREN, "')' attendue apres la variable d'erreur dans 'catch'")
        elif self.check(TokenType.IDENTIFIER):
            error_var = self.advance().value

        if self.match(TokenType.COLON):
            pass

        catch_body = self.parse_block_or_statement()
        return TryCatchStmt(try_body=try_body, error_var=error_var, catch_body=catch_body, line=line)

    def parse_throw_stmt(self) -> ThrowStmt:
        line = self.tokens[self.pos - 1].line
        expr = self.parse_expression()
        if not self.is_at_end() and not self.check(TokenType.DEDENT):
            self.match(TokenType.NEWLINE)
        return ThrowStmt(expr=expr, line=line)

    def parse_block_or_statement(self) -> Stmt:
        self.skip_newlines()
        if self.match(TokenType.INDENT):
            statements: List[Stmt] = []
            while not self.check(TokenType.DEDENT) and not self.is_at_end():
                self.skip_newlines()
                if self.check(TokenType.DEDENT):
                    break
                s = self.parse_statement()
                if s:
                    statements.append(s)
                self.skip_newlines()
            self.consume(TokenType.DEDENT, "Dédentation attendue à la fin du bloc")
            return Block(statements=statements)
        elif self.match(TokenType.LBRACE):
            statements: List[Stmt] = []
            while not self.check(TokenType.RBRACE) and not self.is_at_end():
                self.skip_newlines()
                if self.check(TokenType.RBRACE):
                    break
                s = self.parse_statement()
                if s:
                    statements.append(s)
                self.skip_newlines()
            self.consume(TokenType.RBRACE, "'}' attendu à la fin du bloc")
            return Block(statements=statements)
        else:
            s = self.parse_statement()
            return Block(statements=[s]) if s else Block(statements=[])

    # --- EXPRESSIONS ---

    def parse_expression(self) -> Expr:
        return self.parse_arrow_or_logical_or()

    def parse_arrow_or_logical_or(self) -> Expr:
        # Détection fonction fléchée : `x => ...`
        if self.check(TokenType.IDENTIFIER) and self.peek(1).type == TokenType.ARROW:
            param_tok = self.advance()
            self.advance() # consume =>
            body = self.parse_expression()
            return ArrowFunc(params=[param_tok.value], body=body, line=param_tok.line)

        # Détection fonction fléchée : `(a, b) => ...`
        if self.check(TokenType.LPAREN):
            # Regarder si c'est de la forme (ident, ...) =>
            idx = 1
            is_arrow = False
            params = []
            while self.peek(idx).type != TokenType.EOF:
                tok = self.peek(idx)
                if tok.type == TokenType.IDENTIFIER:
                    params.append(tok.value)
                    idx += 1
                    if self.peek(idx).type == TokenType.COMMA:
                        idx += 1
                        continue
                    elif self.peek(idx).type == TokenType.RPAREN:
                        idx += 1
                        if self.peek(idx).type == TokenType.ARROW:
                            is_arrow = True
                        break
                    else:
                        break
                elif tok.type == TokenType.RPAREN:
                    idx += 1
                    if self.peek(idx).type == TokenType.ARROW:
                        is_arrow = True
                    break
                else:
                    break

            if is_arrow:
                line = self.current().line
                # Consomme les tokens
                for _ in range(idx + 1):
                    self.advance()
                body = self.parse_expression()
                return ArrowFunc(params=params, body=body, line=line)

        return self.parse_logical_or()

    def parse_logical_or(self) -> Expr:
        expr = self.parse_logical_and()
        while self.match(TokenType.OR):
            op = "or"
            right = self.parse_logical_and()
            expr = BinaryOp(left=expr, op=op, right=right, line=expr.line)
        return expr

    def parse_logical_and(self) -> Expr:
        expr = self.parse_equality()
        while self.match(TokenType.AND):
            op = "and"
            right = self.parse_equality()
            expr = BinaryOp(left=expr, op=op, right=right, line=expr.line)
        return expr

    def parse_equality(self) -> Expr:
        expr = self.parse_comparison()
        while self.match(TokenType.EQUAL_EQUAL, TokenType.BANG_EQUAL):
            op = self.tokens[self.pos - 1].value
            right = self.parse_comparison()
            expr = BinaryOp(left=expr, op=op, right=right, line=expr.line)
        return expr

    def parse_comparison(self) -> Expr:
        expr = self.parse_term()
        while self.match(TokenType.LESS, TokenType.LESS_EQUAL, TokenType.GREATER, TokenType.GREATER_EQUAL):
            op = self.tokens[self.pos - 1].value
            right = self.parse_term()
            expr = BinaryOp(left=expr, op=op, right=right, line=expr.line)
        return expr

    def parse_term(self) -> Expr:
        expr = self.parse_factor()
        while self.match(TokenType.PLUS, TokenType.MINUS):
            op = self.tokens[self.pos - 1].value
            right = self.parse_factor()
            expr = BinaryOp(left=expr, op=op, right=right, line=expr.line)
        return expr

    def parse_factor(self) -> Expr:
        expr = self.parse_unary()
        while self.match(TokenType.STAR, TokenType.SLASH, TokenType.PERCENT):
            op = self.tokens[self.pos - 1].value
            right = self.parse_unary()
            expr = BinaryOp(left=expr, op=op, right=right, line=expr.line)
        return expr

    def parse_unary(self) -> Expr:
        if self.match(TokenType.MINUS, TokenType.NOT):
            tok = self.tokens[self.pos - 1]
            op = "-" if tok.type == TokenType.MINUS else "not"
            operand = self.parse_unary()
            return UnaryOp(op=op, operand=operand, line=tok.line)
        return self.parse_call_and_access()

    def parse_call_and_access(self) -> Expr:
        expr = self.parse_primary()

        while True:
            if self.match(TokenType.LPAREN):
                # Appel de fonction ou constructeur
                args = []
                if not self.check(TokenType.RPAREN):
                    args.append(self.parse_argument())
                    while self.match(TokenType.COMMA):
                        args.append(self.parse_argument())
                self.consume(TokenType.RPAREN, "Parenthèse fermante ')' attendue")
                expr = CallExpr(callee=expr, args=args, line=expr.line)
            elif self.match(TokenType.DOT):
                # Accès membre .champ ou .methode
                member_tok = self.consume(TokenType.IDENTIFIER, "Nom de propriété ou méthode attendu après '.'")
                expr = MemberAccess(object=expr, member=member_tok.value, line=expr.line)
            elif self.match(TokenType.LBRACKET):
                # Accès indexé liste[0] ou tranche liste[start:end]
                line = self.tokens[self.pos - 1].line
                if self.match(TokenType.COLON):
                    # Slicing [:end] ou [:]
                    end_expr = None
                    if not self.check(TokenType.RBRACKET):
                        end_expr = self.parse_expression()
                    self.consume(TokenType.RBRACKET, "Crochet fermant ']' attendu après tranche")
                    expr = SliceExpr(object=expr, start=None, end=end_expr, line=line)
                else:
                    first_expr = self.parse_expression()
                    if self.match(TokenType.COLON):
                        # Slicing [start:end] ou [start:]
                        end_expr = None
                        if not self.check(TokenType.RBRACKET):
                            end_expr = self.parse_expression()
                        self.consume(TokenType.RBRACKET, "Crochet fermant ']' attendu après tranche")
                        expr = SliceExpr(object=expr, start=first_expr, end=end_expr, line=line)
                    else:
                        self.consume(TokenType.RBRACKET, "Crochet fermant ']' attendu après index")
                        expr = IndexAccess(object=expr, index=first_expr, line=line)
            else:
                break

        return expr

    def parse_argument(self) -> Expr:
        # Support argument nommé ident: expr
        if self.check(TokenType.IDENTIFIER) and self.peek(1).type == TokenType.COLON:
            name_tok = self.advance()
            self.advance()  # consume COLON
            val = self.parse_expression()
            return NamedArg(name=name_tok.value, value=val, line=name_tok.line)
        return self.parse_expression()

    def _parse_interpolated_string(self, text: str, line: int) -> Expr:
        if '{' not in text:
            return Literal(value=text, line=line)

        segments = []
        i = 0
        n = len(text)
        current_lit = []

        while i < n:
            if text[i] == '\\' and i + 1 < n and text[i+1] == '{':
                current_lit.append('{')
                i += 2
            elif text[i] == '{':
                depth = 1
                j = i + 1
                while j < n and depth > 0:
                    if text[j] == '{':
                        depth += 1
                    elif text[j] == '}':
                        depth -= 1
                    j += 1
                if depth == 0:
                    expr_str = text[i+1 : j-1]
                    if not expr_str.strip():
                        current_lit.append(text[i:j])
                        i = j
                        continue
                    try:
                        sub_toks = Lexer(expr_str).tokenize()
                        sub_p = Parser(sub_toks)
                        inner_expr = sub_p.parse_expression()
                        lit_str = "".join(current_lit)
                        if lit_str:
                            segments.append(Literal(value=lit_str, line=line))
                        current_lit = []
                        segments.append(inner_expr)
                    except Exception:
                        current_lit.append(text[i:j])
                    i = j
                else:
                    current_lit.append(text[i])
                    i += 1
            else:
                current_lit.append(text[i])
                i += 1

        lit_str = "".join(current_lit)
        if lit_str:
            segments.append(Literal(value=lit_str, line=line))

        if not segments:
            return Literal(value="", line=line)
        if len(segments) == 1:
            if isinstance(segments[0], Literal) and isinstance(segments[0].value, str):
                return segments[0]
            return BinaryOp(left=Literal(value="", line=line), op="+", right=segments[0], line=line)

        res = segments[0]
        if not isinstance(res, Literal) or not isinstance(res.value, str):
            res = BinaryOp(left=Literal(value="", line=line), op="+", right=res, line=line)

        for seg in segments[1:]:
            res = BinaryOp(left=res, op="+", right=seg, line=line)

        return res

    def parse_primary(self) -> Expr:
        tok = self.current()

        if self.match(TokenType.STRING):
            prev = self.tokens[self.pos - 1]
            return self._parse_interpolated_string(prev.value, prev.line)

        if self.match(TokenType.NUMBER, TokenType.BOOLEAN):
            prev = self.tokens[self.pos - 1]
            return Literal(value=prev.value, line=prev.line)

        if self.match(TokenType.NULL):
            prev = self.tokens[self.pos - 1]
            return Literal(value=None, line=prev.line)

        if self.match(TokenType.IDENTIFIER):
            prev = self.tokens[self.pos - 1]
            return Identifier(name=prev.value, line=prev.line)

        if self.match(TokenType.LBRACKET):
            # Liste littérale [1, 2, 3]
            line = tok.line
            elements = []
            if not self.check(TokenType.RBRACKET):
                elements.append(self.parse_expression())
                while self.match(TokenType.COMMA):
                    if self.check(TokenType.RBRACKET):
                        break
                    elements.append(self.parse_expression())
            self.consume(TokenType.RBRACKET, "Crochet fermant ']' attendu")
            return ListLiteral(elements=elements, line=line)

        if self.match(TokenType.LBRACE):
            # Dictionnaire littéral {"a": 1, b: 2}
            line = tok.line
            keys = []
            values = []
            if not self.check(TokenType.RBRACE):
                if self.check(TokenType.IDENTIFIER) and self.peek(1).type == TokenType.COLON:
                    k_tok = self.advance()
                    k = Literal(value=k_tok.value, line=k_tok.line)
                else:
                    k = self.parse_expression()
                self.consume(TokenType.COLON, "':' attendu après la clé du dictionnaire")
                v = self.parse_expression()
                keys.append(k)
                values.append(v)
                while self.match(TokenType.COMMA):
                    if self.check(TokenType.RBRACE):
                        break
                    if self.check(TokenType.IDENTIFIER) and self.peek(1).type == TokenType.COLON:
                        k_tok = self.advance()
                        k = Literal(value=k_tok.value, line=k_tok.line)
                    else:
                        k = self.parse_expression()
                    self.consume(TokenType.COLON, "':' attendu après la clé du dictionnaire")
                    v = self.parse_expression()
                    keys.append(k)
                    values.append(v)
            self.consume(TokenType.RBRACE, "Accolade fermante '}' attendue")
            return MapLiteral(keys=keys, values=values, line=line)

        if self.match(TokenType.LPAREN):
            line = tok.line
            expr = self.parse_expression()
            self.consume(TokenType.RPAREN, "Parenthèse fermante ')' attendue")
            return expr

        self._error(f"Expression inattendue : '{tok.value}' (type: {tok.type.name})", tok)
