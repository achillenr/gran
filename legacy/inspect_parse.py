# Parse stmts
p = {"tokens": tokens, "pos": 0, "len": len(tokens)}
def dp_curr(p): return p["tokens"][p["pos"]] if p["pos"] < p["len"] else {"type": "EOF", "val": ""}
def dp_adv(p):
    t = dp_curr(p)
    p["pos"] += 1
    return t
def dp_check(p, ttype): return dp_curr(p)["type"] == ttype
def dp_match(p, ttype):
    if dp_check(p, ttype):
        dp_adv(p)
        return True
    return False
def dp_skip_nl(p):
    while dp_check(p, "NEWLINE"): dp_adv(p)

def dp_parse_block(p):
    stmts = []
    dp_skip_nl(p)
    if dp_match(p, "INDENT"):
        dp_skip_nl(p)
        while not dp_check(p, "DEDENT") and not dp_check(p, "EOF"):
            prev_pos = p["pos"]
            s = dp_parse_stmt(p)
            if s: stmts.append(s)
            dp_skip_nl(p)
            if p["pos"] <= prev_pos: dp_adv(p)
        dp_match(p, "DEDENT")
    else:
        s = dp_parse_stmt(p)
        if s: stmts.append(s)
    return stmts

def dp_parse_primary(p):
    dp_skip_nl(p)
    t = dp_curr(p)
    if t["type"] in ("NUMBER", "STRING", "TRUE", "FALSE", "IDENT"):
        dp_adv(p)
        return {"kind": t["type"], "val": t["val"]}
    dp_adv(p)
    return {"kind": "LIT", "val": "0"}

def dp_parse_calls(p):
    expr = dp_parse_primary(p)
    while True:
        if dp_match(p, "LPAREN"):
            while not dp_check(p, "RPAREN"): dp_adv(p)
            dp_match(p, "RPAREN")
            expr = {"kind": "CallExpr", "callee": expr}
        elif dp_match(p, "LBRACKET"):
            dp_adv(p)
            dp_match(p, "RBRACKET")
            expr = {"kind": "IndexExpr", "target": expr}
        elif dp_match(p, "DOT"):
            m = dp_adv(p)["val"]
            if dp_match(p, "LPAREN"):
                while not dp_check(p, "RPAREN"): dp_adv(p)
                dp_match(p, "RPAREN")
                expr = {"kind": "MethodCall", "method": m}
            else:
                expr = {"kind": "MemberExpr", "name": m}
        else: break
    return expr

def dp_parse_expr(p):
    return dp_parse_calls(p)

def dp_parse_stmt(p):
    dp_skip_nl(p)
    if dp_match(p, "FN"):
        fn_name = dp_adv(p)["val"]
        while not dp_check(p, "RPAREN"): dp_adv(p)
        dp_match(p, "RPAREN")
        dp_match(p, "COLON")
        body = dp_parse_block(p)
        return {"kind": "FnDecl", "name": fn_name, "body": body}
    if dp_match(p, "RETURN"):
        expr = dp_parse_expr(p)
        return {"kind": "ReturnStmt", "expr": expr}
    if dp_match(p, "IF"):
        dp_adv(p)
        dp_match(p, "COLON")
        then = dp_parse_block(p)
        return {"kind": "IfStmt", "then": then}
    if dp_match(p, "WHILE"):
        dp_adv(p)
        dp_match(p, "COLON")
        body = dp_parse_block(p)
        return {"kind": "WhileStmt", "body": body}
    if dp_match(p, "VAR"):
        dp_adv(p)
        if dp_match(p, "ASSIGN"): dp_parse_expr(p)
        return {"kind": "VarDecl"}
    expr = dp_parse_expr(p)
    if dp_match(p, "ASSIGN") or dp_match(p, "PLUS_EQ"):
        dp_parse_expr(p)
        return {"kind": "AssignStmt"}
    return {"kind": "ExprStmt", "expr": expr}

stmts = []
dp_skip_nl(p)
while not dp_check(p, "EOF"):
    prev = p["pos"]
    s = dp_parse_stmt(p)
    if s: stmts.append(s)
    dp_skip_nl(p)
    if p["pos"] <= prev: dp_adv(p)

print(f"Parsed {len(stmts)} top-level statements:")
for idx, s in enumerate(stmts):
    print(f"{idx}: {s['kind']}", s.get('name', ''))
