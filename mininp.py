# -*- coding: utf-8 -*-
"""جایگزین سبک numpy — فقط همان چند تابعی که این اپ لازم دارد.
دلیل: کامپایل numpy با NDK r25b روی C++17 شکست می‌خورد و APK را غیرقابل ساخت می‌کرد.
این پیاده‌سازی خالص پایتون است، پس هیچ کامپایل C/C++ لازم نیست."""


class _Arr(list):
    """لیست اعداد با عملگرهای برداری ساده."""

    def _bin(self, other, fn):
        if isinstance(other, (list, tuple)):
            return _Arr(fn(a, b) for a, b in zip(self, other))
        return _Arr(fn(a, other) for a in self)

    def __add__(self, o): return self._bin(o, lambda a, b: a + b)
    def __radd__(self, o): return self._bin(o, lambda a, b: b + a)
    def __sub__(self, o): return self._bin(o, lambda a, b: a - b)
    def __rsub__(self, o): return self._bin(o, lambda a, b: b - a)
    def __mul__(self, o): return self._bin(o, lambda a, b: a * b)
    def __rmul__(self, o): return self._bin(o, lambda a, b: b * a)
    def __truediv__(self, o): return self._bin(o, lambda a, b: a / b)
    def __gt__(self, o): return self._bin(o, lambda a, b: a > b)
    def __lt__(self, o): return self._bin(o, lambda a, b: a < b)
    def __abs__(self): return _Arr(abs(a) for a in self)
    def __neg__(self): return _Arr(-a for a in self)

    def __getitem__(self, k):
        if isinstance(k, slice):
            return _Arr(list.__getitem__(self, k))
        if isinstance(k, tuple):
            r, c = k
            return _Arr(row[c] for row in self)
        v = list.__getitem__(self, k)
        return _Arr(v) if isinstance(v, list) else v

    def mean(self):
        return sum(self) / len(self) if self else 0.0


def array(rows, dtype=None):
    return _Arr(_Arr(float(v) for v in r) for r in rows)


def empty_like(x):
    return _Arr([0.0] * len(x))


def diff(x):
    return _Arr(x[i + 1] - x[i] for i in range(len(x) - 1))


def where(cond, a, b):
    if isinstance(b, (list, tuple)):
        return _Arr(va if c else vb for c, va, vb in zip(cond, a, b))
    return _Arr(va if c else b for c, va in zip(cond, a))


def maximum(a, b):
    if isinstance(b, (list, tuple)):
        return _Arr(max(x, y) for x, y in zip(a, b))
    return _Arr(max(x, b) for x in a)


def mean(x):
    x = list(x)
    return sum(x) / len(x) if x else 0.0
