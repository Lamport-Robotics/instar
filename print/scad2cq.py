"""Builds solids from the small part of OpenSCAD that Instar's drawing programs write:
cube, cylinder, translate, rotate, union, difference, numbers with + - * /. Nothing is evaluated as code.

    solids = load("finger_index.scad")     # one cadquery solid per top-level statement
"""
import re

import cadquery as cq

TOKEN = re.compile(r"\s*(//[^\n]*|\$?[A-Za-z_][A-Za-z_0-9]*|\d+\.?\d*(?:[eE][-+]?\d+)?|\.\d+|[()\[\]{},;=+\-*/])")


def tokens(text):
    out, at = [], 0
    text = text.rstrip()
    while at < len(text):
        m = TOKEN.match(text, at)
        if not m:
            raise ValueError(f"cannot read: {text[at:at + 30]!r}")
        at = m.end()
        if not m.group(1).startswith("//"):
            out.append(m.group(1))
    return out


class Reader:
    def __init__(self, text):
        self.t, self.i = tokens(text), 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def take(self, want=None):
        tok = self.peek()
        if tok is None or (want is not None and tok != want):
            raise ValueError(f"wanted {want!r}, found {tok!r} at token {self.i}")
        self.i += 1
        return tok

    # numbers: + - * / and brackets only
    def expr(self):
        v = self.term()
        while self.peek() in ("+", "-"):
            v = v + self.term() if self.take() == "+" else v - self.term()
        return v

    def term(self):
        v = self.factor()
        while self.peek() in ("*", "/"):
            v = v * self.factor() if self.take() == "*" else v / self.factor()
        return v

    def factor(self):
        tok = self.take()
        if tok == "-":
            return -self.factor()
        if tok == "+":
            return self.factor()
        if tok == "(":
            v = self.expr()
            self.take(")")
            return v
        return float(tok)

    def value(self):
        if self.peek() == "[":
            self.take("[")
            vals = []
            while self.peek() != "]":
                vals.append(self.expr())
                if self.peek() == ",":
                    self.take(",")
            self.take("]")
            return vals
        return self.expr()

    def args(self):
        self.take("(")
        pos, named = [], {}
        while self.peek() != ")":
            if self.i + 1 < len(self.t) and self.t[self.i + 1] == "=" and re.match(r"\$?[A-Za-z_]", self.peek()):
                k = self.take()
                self.take("=")
                named[k] = self.value()
            else:
                pos.append(self.value())
            if self.peek() == ",":
                self.take(",")
        self.take(")")
        return pos, named

    def statement(self):
        """One solid, or None for a setting such as $fn=72;"""
        name = self.take()
        if self.peek() == "=":
            self.take("=")
            self.value()
            self.take(";")
            return None
        pos, named = self.args()
        if name == "cube":
            x, y, z = pos[0]
            self.take(";")
            return cq.Workplane("XY").box(x, y, z, centered=False).val()
        if name == "cylinder":
            r = named["r"] if "r" in named else named["d"] / 2
            self.take(";")
            return cq.Workplane("XY").circle(r).extrude(named["h"]).val()
        if name in ("union", "difference"):
            self.take("{")
            kids = []
            while self.peek() != "}":
                k = self.statement()
                if k is not None:
                    kids.append(k)
            self.take("}")
            out = kids[0]
            for k in kids[1:]:
                out = out.fuse(k) if name == "union" else out.cut(k)
            return out.clean()
        if name == "translate":
            return self.statement().moved(cq.Location(cq.Vector(*pos[0])))
        if name == "rotate":
            a, b, c = pos[0]
            s = self.statement()
            for ang, axis in ((a, (1, 0, 0)), (b, (0, 1, 0)), (c, (0, 0, 1))):
                if ang:
                    s = s.rotate(cq.Vector(0, 0, 0), cq.Vector(*axis), ang)
            return s
        raise ValueError(f"not in the part of OpenSCAD this reads: {name}")


def load(path):
    r = Reader(open(path).read())
    out = []
    while r.peek() is not None:
        s = r.statement()
        if s is not None:
            out.append(s)
    return out
