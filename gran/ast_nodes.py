from dataclasses import dataclass
from typing import Any, List, Optional

@dataclass
class ASTNode:
    line: int = 0

# --- EXPRESSIONS ---

@dataclass
class Expr(ASTNode):
    pass

@dataclass
class Literal(Expr):
    value: Any = None

@dataclass
class Identifier(Expr):
    name: str = ""

@dataclass
class BinaryOp(Expr):
    left: Expr = None
    op: str = ""
    right: Expr = None

@dataclass
class UnaryOp(Expr):
    op: str = ""
    operand: Expr = None

@dataclass
class ListLiteral(Expr):
    elements: List[Expr] = None

@dataclass
class MemberAccess(Expr):
    object: Expr = None
    member: str = ""

@dataclass
class IndexAccess(Expr):
    object: Expr = None
    index: Expr = None

@dataclass
class SliceExpr(Expr):
    object: Expr = None
    start: Optional[Expr] = None
    end: Optional[Expr] = None

@dataclass
class MapLiteral(Expr):
    keys: List[Expr] = None
    values: List[Expr] = None

@dataclass
class NamedArg(Expr):
    name: str = ""
    value: Expr = None

@dataclass
class CallExpr(Expr):
    callee: Expr = None
    args: List[Expr] = None

@dataclass
class ArrowFunc(Expr):
    params: List[str] = None
    body: Any = None  # Expr ou Block

# --- STATEMENTS ---

@dataclass
class Stmt(ASTNode):
    pass

@dataclass
class VarDecl(Stmt):
    name: str = ""
    initializer: Optional[Expr] = None

@dataclass
class ConstDecl(Stmt):
    name: str = ""
    value: Expr = None

@dataclass
class AssignStmt(Stmt):
    target: Expr = None  # Identifier ou MemberAccess
    value: Expr = None

@dataclass
class PrintStmt(Stmt):
    expressions: List[Expr] = None

@dataclass
class ExprStmt(Stmt):
    expr: Expr = None

@dataclass
class IfStmt(Stmt):
    condition: Expr = None
    then_branch: Stmt = None
    else_branch: Optional[Stmt] = None

@dataclass
class WhileStmt(Stmt):
    condition: Expr = None
    body: Stmt = None

@dataclass
class ForInStmt(Stmt):
    var_name: str = ""
    collection: Expr = None
    body: Stmt = None

@dataclass
class EntityDecl(Stmt):
    name: str = ""
    fields: List[VarDecl] = None

@dataclass
class OnStmt(Stmt):
    entity_name: str = ""
    event_name: str = ""
    params: List[str] = None
    body: Stmt = None

@dataclass
class EmitStmt(Stmt):
    target: Expr = None
    event_name: str = ""
    args: List[Expr] = None

@dataclass
class GranMainStmt(Stmt):
    body: Stmt = None

@dataclass
class FnDecl(Stmt):
    name: str = ""
    params: List[str] = None
    body: Stmt = None

@dataclass
class ReturnStmt(Stmt):
    value: Optional[Expr] = None

@dataclass
class BreakStmt(Stmt):
    pass

@dataclass
class ContinueStmt(Stmt):
    pass

@dataclass
class ImportStmt(Stmt):
    path: str = ""

@dataclass
class TryCatchStmt(Stmt):
    try_body: Stmt = None
    error_var: Optional[str] = None
    catch_body: Stmt = None

@dataclass
class ThrowStmt(Stmt):
    expr: Expr = None

@dataclass
class Block(Stmt):
    statements: List[Stmt] = None

@dataclass
class Program(ASTNode):
    statements: List[Stmt] = None
