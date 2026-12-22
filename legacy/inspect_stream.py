from pathlib import Path

source = Path("stdlib/stream.gran").read_text(encoding="utf-8")

def is_alpha(c): return (c >= "a" and c <= "z") or (c >= "A" and c <= "Z") or c == "_"
def is_digit(c): return c >= "0" and c <= "9"
def is_alnum(c): return is_alpha(c) or is_digit(c)

tokens = []
length = len(source)
pos = 0
line = 1
paren_depth = 0
indent_stack = [0]

while pos < length:
    c = source[pos]
    if c == "\n":
        line += 1
        pos += 1
        if paren_depth == 0:
            spaces = 0
            while pos < length and (source[pos] == " " or source[pos] == "\t"):
                if source[pos] == "\t": spaces += 4
                else: spaces += 1
                pos += 1
            if pos < length and source[pos] != "\n" and source[pos] != "\r":
                if pos + 1 < length and source[pos] == "/" and source[pos+1] == "/":
                    pass
                else:
                    cur_indent = indent_stack[-1]
                    if spaces > cur_indent:
                        indent_stack.append(spaces)
                        tokens.append({"type": "INDENT", "val": str(spaces), "line": line})
                    else:
                        while spaces < indent_stack[-1]:
                            indent_stack.pop()
                            tokens.append({"type": "DEDENT", "val": "", "line": line})
            tokens.append({"type": "NEWLINE", "val": "\n", "line": line})
    elif c == " " or c == "\t" or c == "\r":
        pos += 1
    elif c == "/" and pos + 1 < length and source[pos+1] == "/":
        while pos < length and source[pos] != "\n": pos += 1
    elif is_alpha(c):
        start = pos
        while pos < length and is_alnum(source[pos]): pos += 1
        word = source[start:pos]
        if word == "return": tokens.append({"type": "RETURN", "val": word, "line": line})
        elif word == "fn": tokens.append({"type": "FN", "val": word, "line": line})
        elif word == "var": tokens.append({"type": "VAR", "val": word, "line": line})
        elif word == "if": tokens.append({"type": "IF", "val": word, "line": line})
        elif word == "while": tokens.append({"type": "WHILE", "val": word, "line": line})
        elif word == "true": tokens.append({"type": "TRUE", "val": word, "line": line})
        elif word == "false": tokens.append({"type": "FALSE", "val": word, "line": line})
        elif word == "null": tokens.append({"type": "NULL", "val": word, "line": line})
        elif word == "not": tokens.append({"type": "NOT", "val": word, "line": line})
        else: tokens.append({"type": "IDENT", "val": word, "line": line})
    elif is_digit(c):
        start = pos
        while pos < length and is_digit(source[pos]): pos += 1
        tokens.append({"type": "NUMBER", "val": source[start:pos], "line": line})
    elif c == ":": tokens.append({"type": "COLON", "val": ":", "line": line}); pos += 1
    elif c == "(": tokens.append({"type": "LPAREN", "val": "(", "line": line}); pos += 1
    elif c == ")": tokens.append({"type": "RPAREN", "val": ")", "line": line}); pos += 1
    elif c == "[": tokens.append({"type": "LBRACKET", "val": "[", "line": line}); pos += 1
    elif c == "]": tokens.append({"type": "RBRACKET", "val": "]", "line": line}); pos += 1
    elif c == ".": tokens.append({"type": "DOT", "val": ".", "line": line}); pos += 1
    elif c == ",": tokens.append({"type": "COMMA", "val": ",", "line": line}); pos += 1
    elif c == "=": tokens.append({"type": "ASSIGN", "val": "=", "line": line}); pos += 1
    elif c == "+":
        if pos + 1 < length and source[pos+1] == "=":
            tokens.append({"type": "PLUS_EQ", "val": "+=", "line": line})
            pos += 2
        else:
            tokens.append({"type": "PLUS", "val": "+", "line": line})
            pos += 1
    else: pos += 1

while len(indent_stack) > 1:
    indent_stack.pop()
    tokens.append({"type": "DEDENT", "val": "", "line": line})

tokens.append({"type": "EOF", "val": "", "line": line})

print("Last 20 tokens of stream.gran:")
for t in tokens[-20:]:
    print(t)
