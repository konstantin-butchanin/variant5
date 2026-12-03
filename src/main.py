"""Транслятор учебного языка варианта 5 в TOML."""

import argparse
import operator
import sys
from pathlib import Path

import pyparsing as pp


OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul,
       "/": operator.truediv, "mod": operator.mod, "abs": abs}


def fold(tokens):
    """Вычисляет цепочку операций одного приоритета слева направо."""
    first, *rest = tokens[0]
    for sign, value in zip(rest[::2], rest[1::2]):
        first = OPS[sign](first, value)
    return first


def grammar():
    """Строит грамматику с отдельной таблицей констант для каждого файла."""
    constants = {}
    name = pp.Regex("[A-Z]+")
    number = pp.Regex(r"[+-]?(?:0|[1-9][0-9]*)")
    number.set_parse_action(lambda t: int(t[0]))
    value, expr = pp.Forward(), pp.Forward()
    lp, rp, comma = map(pp.Suppress, "(),")
    ref = name.copy().set_parse_action(lambda t: [constants[t[0]]])
    absolute = "abs" + lp + expr + rp
    modulo = "mod" + lp + expr + comma + expr + rp
    func = (absolute | modulo).set_parse_action(lambda t: OPS[t[0]](*t[1:]))
    expr <<= pp.infix_notation(number | ref | func, [
        (pp.one_of("* /"), 2, pp.OpAssoc.LEFT, fold),
        (pp.one_of("+ -"), 2, pp.OpAssoc.LEFT, fold),
    ])
    pair = pp.Group(name + pp.Suppress(":") + value)
    pairs = pp.Optional(pp.DelimitedList(pair, allow_trailing_delim=True))
    mapping = pp.Suppress("{") + pairs + pp.Suppress("}")
    mapping.set_parse_action(make_mapping)
    value <<= number | mapping | (pp.Suppress("#(") + expr + rp)
    decl = name + pp.Suppress("<-") + value + pp.Suppress(";")

    def declare(tokens):
        key, item = tokens
        if key in constants:
            raise ValueError(f"Повторное объявление {key}")
        constants[key] = item
        return []

    decl.set_parse_action(declare)
    return (decl[...] + mapping).ignore(pp.Regex(r"--\[\[(?s:.*?)\]\]"))


def make_mapping(tokens):
    """Собирает словарь и проверяет уникальность ключей."""
    result = {}
    for key, value in tokens:
        if key in result:
            raise ValueError(f"Повторный ключ {key}")
        result[key] = value
    return [result]


def literal(value):
    """Записывает число или вложенную таблицу в синтаксисе TOML."""
    if isinstance(value, dict):
        items = (f"{key} = {literal(v)}" for key, v in value.items())
        return "{" + ", ".join(items) + "}"
    return str(value)


def translate(source):
    """Возвращает TOML или сообщение об ошибке через ValueError."""
    try:
        data = grammar().parse_string(source, parse_all=True)[0]
    except pp.ParseBaseException as exc:
        raise ValueError(f"Строка {exc.lineno}, столбец {exc.col}") from exc
    except KeyError as exc:
        raise ValueError(f"Неизвестная константа {exc}") from exc
    except (ArithmeticError, TypeError) as exc:
        raise ValueError(f"Ошибка вычисления: {exc}") from exc
    return "".join(f"{key} = {literal(v)}\n" for key, v in data.items())


def main():
    """Читает и записывает файлы, заданные ключами командной строки."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-i", "--input", type=Path, required=True)
    parser.add_argument("-o", "--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = translate(args.input.read_text(encoding="utf-8-sig"))
        args.output.write_text(result, encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
