"""Safe arithmetic: walks the syntax tree instead of using eval()."""

import ast
import operator
import re

OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _walk(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        value = node.value
    elif isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
        value = OPS[type(node.op)](_walk(node.operand))
    elif isinstance(node, ast.BinOp) and type(node.op) in OPS:
        left, right = _walk(node.left), _walk(node.right)
        if isinstance(node.op, ast.Pow) and (abs(right) > 100 or abs(left) > 1e6):
            raise ValueError("power too large")
        value = OPS[type(node.op)](left, right)
    else:
        raise ValueError("unsupported")
    if isinstance(value, complex) or abs(value) > 1e15:
        raise ValueError("out of range")
    return value


def calculate(expression):
    expr = expression.lower()
    for word, symbol in (
        ("multiplied by", "*"),
        ("divided by", "/"),
        ("percent of", "/100*"),
        ("% of", "/100*"),
        ("plus", "+"),
        ("minus", "-"),
        ("times", "*"),
        ("x", "*"),
        ("×", "*"),
        ("÷", "/"),
        ("^", "**"),
    ):
        expr = expr.replace(word, symbol)
    try:
        if len(expr) > 100:
            raise ValueError("too long")
        result = _walk(ast.parse(re.sub(r"\s+", "", expr), mode="eval").body)
    except ZeroDivisionError:
        return "I can't divide by zero."
    except (ValueError, SyntaxError, OverflowError):
        return "I couldn't calculate that."
    return (
        f"The answer is {round(result, 6):g}."
        if isinstance(result, float)
        else f"The answer is {result}."
    )
