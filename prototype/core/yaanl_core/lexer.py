"""
YAANL Lexer implementing RFC-0002 v1.2 Section 2.1 lexical rules.
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .diagnostics import YAANLParseError

KEYWORDS = {
    "unit",
    "domain",
    "tier",
    "pure",
    "effect",
    "stochastic",
    "deps",
    "pkg",
    "carrier",
    "mem",
    "tool",
    "types",
    "record",
    "sum",
    "spec",
    "in",
    "out",
    "pre",
    "post",
    "raises",
    "where",
    "forall",
    "impl",
    "assert",
    "else",
    "raise",
    "return",
    "call",
    "seq",
    "field",
    "match",
    "loop",
    "max",
    "unbounded",
    "init",
    "try",
    "catch",
    "finally",
    "atomic",
    "on_abort",
    "par",
    "join",
    "infer",
    "seeded",
    "sample",
    "seam",
    "mode",
    "frame",
    "value",
    "project",
    "true",
    "false",
}

MULTI_CHAR_OPS = [
    ("@ai-hint", "AT_AI_HINT"),
    ("@doc", "AT_DOC"),
    ("=>", "FAT_ARROW"),
    ("->", "ARROW"),
    ("..", "DOTDOT"),
    ("==", "EQEQ"),
    ("!=", "NEQ"),
    ("<=", "LE"),
    (">=", "GE"),
    ("&&", "ANDAND"),
    ("||", "OROR"),
]

SINGLE_CHAR_TOKENS = {
    "{": "LBRACE",
    "}": "RBRACE",
    "(": "LPAREN",
    ")": "RPAREN",
    "[": "LBRACKET",
    "]": "RBRACKET",
    "<": "LT",
    ">": "GT",
    ":": "COLON",
    ";": "SEMI",
    ",": "COMMA",
    ".": "DOT",
    "|": "PIPE",
    "=": "EQ",
    "!": "BANG",
    "+": "PLUS",
    "-": "MINUS",
    "*": "STAR",
}

NODE_ID_RE = re.compile(r"^n[0-9]+$")
CONTRACT_ID_RE = re.compile(r"^c_[a-zA-Z0-9_]+$")
IDENT_START_RE = re.compile(r"[A-Za-z_]")
IDENT_CONT_RE = re.compile(r"[A-Za-z0-9_]")


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int
    col: int


def tokenize(source: str) -> list[Token]:
    tokens: list[Token] = []
    i = 0
    n = len(source)
    line = 1
    col = 1

    while i < n:
        ch = source[i]

        # Skip whitespace (zero syntactic meaning per RFC-0002 Section 2)
        if ch in " \t\r\n":
            if ch == "\n":
                line += 1
                col = 1
            else:
                col += 1
            i += 1
            continue

        # Multi-char operators & annotations
        matched_multi = False
        for lexeme, kind in MULTI_CHAR_OPS:
            if source.startswith(lexeme, i):
                # Ensure @doc / @ai-hint isn't followed by an identifier character
                end = i + len(lexeme)
                if lexeme.startswith("@") and end < n and IDENT_CONT_RE.match(source[end]):
                    continue
                tokens.append(Token(kind, lexeme, line, col))
                i = end
                col += len(lexeme)
                matched_multi = True
                break
        if matched_multi:
            continue

        # String literal
        if ch == '"':
            start_col = col
            start_line = line
            i += 1
            col += 1
            buf: list[str] = []
            closed = False
            while i < n:
                c = source[i]
                if c == '"':
                    i += 1
                    col += 1
                    closed = True
                    break
                if c == "\\":
                    i += 1
                    col += 1
                    if i >= n:
                        raise YAANLParseError("Unterminated escape sequence in string literal", start_line, start_col)
                    esc = source[i]
                    esc_map = {'"': '"', "\\": "\\", "n": "\n", "r": "\r", "t": "\t"}
                    if esc not in esc_map:
                        raise YAANLParseError(f"Invalid escape '\\{esc}' in string literal", line, col)
                    buf.append(esc_map[esc])
                    i += 1
                    col += 1
                elif c == "\n":
                    raise YAANLParseError("Unescaped newline in string literal", line, col)
                else:
                    buf.append(c)
                    i += 1
                    col += 1
            if not closed:
                raise YAANLParseError("Unterminated string literal", start_line, start_col)
            tokens.append(Token("STRING", "".join(buf), start_line, start_col))
            continue

        # Number literal (INT64 or FLOAT64; unary minus handled in parser for zero ambiguity)
        if ch.isdigit():
            start_col = col
            start = i
            while i < n and source[i].isdigit():
                i += 1
                col += 1
            if i < n and source[i] == "." and (i + 1 < n and source[i + 1].isdigit()):
                i += 1
                col += 1
                while i < n and source[i].isdigit():
                    i += 1
                    col += 1
                tokens.append(Token("FLOAT64", source[start:i], line, start_col))
            else:
                tokens.append(Token("INT64", source[start:i], line, start_col))
            continue

        # Identifiers, keywords, reserved NODE_ID / CONTRACT_ID
        if IDENT_START_RE.match(ch):
            start_col = col
            start = i
            while i < n and IDENT_CONT_RE.match(source[i]):
                i += 1
                col += 1
            word = source[start:i]
            if word in ("true", "false"):
                tokens.append(Token("BOOL", word, line, start_col))
            elif word in KEYWORDS:
                tokens.append(Token(f"KW_{word.upper()}", word, line, start_col))
            elif NODE_ID_RE.match(word):
                tokens.append(Token("NODE_ID", word, line, start_col))
            elif CONTRACT_ID_RE.match(word):
                tokens.append(Token("CONTRACT_ID", word, line, start_col))
            else:
                tokens.append(Token("IDENT", word, line, start_col))
            continue

        # Single-char tokens
        if ch in SINGLE_CHAR_TOKENS:
            tokens.append(Token(SINGLE_CHAR_TOKENS[ch], ch, line, col))
            i += 1
            col += 1
            continue

        raise YAANLParseError(f"Unexpected character {ch!r}", line, col)

    tokens.append(Token("EOF", "", line, col))
    return tokens
