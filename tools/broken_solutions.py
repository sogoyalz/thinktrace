"""How strong are the problems' tests? Break each reference solution in one small way at a time (mutation testing).

A broken solution that passes every test, and yet gives a wrong answer on a random input, shows a missing test:
a learner's wrong solution could pass in the same way. A broken solution that passes and never differs from the
right one is usually the same solution written differently, and is only counted.

    uv run python -m tools.broken_solutions                # all problems, about 15 seconds
    uv run python -m tools.broken_solutions lru-cache -v   # one problem, with those that never differ
"""

from __future__ import annotations

import argparse
import ast
import copy
import json
import os
import random
import signal
import types
from collections.abc import Callable, Iterator
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from functools import partial
from typing import Any

from tools import problems

RANDOM_INPUTS = 600
COMPARE: dict[type[ast.cmpop], type[ast.cmpop]] = {
    ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
    ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is,
}  # fmt: skip
COUNT: dict[type[ast.operator], type[ast.operator]] = {
    ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Add, ast.FloorDiv: ast.Mult, ast.Mod: ast.FloorDiv,
}  # fmt: skip
STATEMENTS = (ast.Assign, ast.AugAssign, ast.Expr, ast.If, ast.Continue, ast.Break, ast.Return)


@dataclass(frozen=True)
class Broken:
    line: int
    what: str
    source: str


@dataclass
class Result:
    problem: str
    tried: int = 0
    # Wrong, and no test notices.
    missed: list[str] = field(default_factory=list)
    # Passes, and gives the right answer to every random input.
    same: list[str] = field(default_factory=list)


def _set(name: str, value: object, node: ast.AST) -> None:
    setattr(node, name, value)


def _replace(name: str, place: int, value: object, node: ast.AST) -> None:
    getattr(node, name)[place] = value


def _drop(name: str, place: int, node: ast.AST) -> None:
    del getattr(node, name)[place]


def broken_versions(tree: ast.Module) -> Iterator[Broken]:
    """The same file, with one thing changed. The maker of random inputs stays as it is."""
    place = {id(node): number for number, node in enumerate(ast.walk(tree))}

    def changed(node: ast.AST, what: str, change: Callable[[ast.AST], None]) -> Broken:
        other = copy.deepcopy(tree)
        change(list(ast.walk(other))[place[id(node)]])
        return Broken(getattr(node, "lineno", 0), what, ast.unparse(other))

    for part in tree.body:
        if not isinstance(part, (ast.FunctionDef, ast.ClassDef)) or part.name == "random_input":
            continue
        for node in ast.walk(part):
            text = ast.unparse(node)
            if isinstance(node, ast.Compare):
                for k, compare in enumerate(node.ops):
                    if new := COMPARE.get(type(compare)):
                        what = f"{text}: {type(compare).__name__} became {new.__name__}"
                        yield changed(node, what, partial(_replace, "ops", k, new()))
            elif isinstance(node, (ast.BinOp, ast.AugAssign)):
                if count := COUNT.get(type(node.op)):
                    what = f"{text}: {type(node.op).__name__} became {count.__name__}"
                    yield changed(node, what, partial(_set, "op", count()))
            elif isinstance(node, ast.BoolOp):
                swapped = ast.Or() if isinstance(node.op, ast.And) else ast.And()
                yield changed(node, f"{text}: and/or swapped", partial(_set, "op", swapped))
                for k in range(len(node.values)):
                    yield changed(node, f"{text}: without part {k + 1}", partial(_drop, "values", k))
            elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
                twice = ast.UnaryOp(ast.Not(), node.operand)
                yield changed(node, f"{text}: without the not", partial(_set, "operand", twice))
            elif isinstance(node, ast.Constant) and isinstance(node.value, bool):
                yield changed(node, f"{text} flipped", partial(_set, "value", not node.value))
            elif isinstance(node, ast.Constant) and isinstance(node.value, int):
                for value in (node.value + 1, node.value - 1):
                    yield changed(node, f"{text} became {value}", partial(_set, "value", value))
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("min", "max"):
                other = "max" if node.func.id == "min" else "min"
                yield changed(node, f"{text}: became {other}", partial(_set, "func", ast.Name(other)))
            for name in ("body", "orelse"):
                block = getattr(node, name, None)
                for k, statement in enumerate(block if isinstance(block, list) else []):
                    words = isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant)
                    if isinstance(statement, STATEMENTS) and not words:
                        gone = changed(node, "", partial(_replace, name, k, ast.Pass()))
                        first = ast.unparse(statement).splitlines()[0]
                        yield Broken(statement.lineno, f"without: {first}", gone.source)


class TooSlow(Exception):
    pass


def _stop(*_: object) -> None:
    raise TooSlow


def _passes(problem_id: str, solve: Callable[..., Any], case: Any, check: str, seconds: float) -> bool:
    """A broken solution may never end, so each case has a time limit."""
    signal.signal(signal.SIGALRM, _stop)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        return problems.passes(problem_id, solve, case, check)
    except (Exception, RecursionError):
        return False
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def try_problem(problem_id: str, without: frozenset[str] = frozenset()) -> Result:
    """`without` names tests to leave out, to show that this check notices when they are missing."""
    folder = problems.PROBLEMS / problem_id
    problem = json.loads((folder / "problem.json").read_text(encoding="utf-8"))
    tests = json.loads((folder / "tests.json").read_text(encoding="utf-8"))
    tests["cases"] = [case for case in tests["cases"] if case["id"] not in without]
    check = tests["check"]
    tree = ast.parse((folder / "reference.py").read_text(encoding="utf-8"))
    right = problems.load_ref(problem_id)
    approaches = [a for a in problem["approaches"] if not a.get("too_slow")]
    small = [case for case in tests["cases"] if not problems.is_large(case)]

    solve = getattr(right, approaches[0]["function"])
    rng = random.Random(7)
    inputs = [right.random_input(rng) for _ in range(RANDOM_INPUTS)]
    others = [
        {"id": f"random-{k}", "kind": "random", "input": given,
         "expected": problems.answer(solve, copy.deepcopy(given), check)}
        for k, given in enumerate(inputs)
    ]  # fmt: skip

    names = {a["function"] for a in problem["approaches"]}
    owner = {
        line: part.name
        for part in tree.body
        if isinstance(part, ast.FunctionDef)
        for line in range(part.lineno, (part.end_lineno or part.lineno) + 1)
    }
    result = Result(problem_id)
    for broken in broken_versions(tree):
        for approach in approaches:
            function = approach["function"]
            if owner.get(broken.line) in names and owner[broken.line] != function:
                continue
            module = types.ModuleType("broken")
            try:
                exec(compile(broken.source, "broken", "exec"), module.__dict__)  # noqa: S102 (our own reference code)
            except Exception:
                continue
            result.tried += 1
            attempt = getattr(module, function)
            if not all(_passes(problem_id, attempt, case, check, 0.5) for case in small):
                continue
            where = f"line {broken.line}, {function}: {broken.what}"
            wrong = next((case for case in others if not _passes(problem_id, attempt, case, check, 0.5)), None)
            if wrong is None:
                result.same.append(where)
                continue
            large = [case for case in problems.cases_for(approach, tests) if problems.is_large(case)]
            if all(_passes(problem_id, attempt, case, check, 6) for case in large):
                result.missed.append(f"{where}; wrong for {json.dumps(wrong['input'])[:200]}")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("problems", nargs="*", help="ids of problems (all when left out)")
    parser.add_argument("-v", "--verbose", action="store_true", help="also those that never differ")
    args = parser.parse_args(argv)
    wanted = args.problems or sorted(path.parent.name for path in problems.PROBLEMS.glob("*/problem.json"))
    results = []
    with ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
        for result in pool.map(try_problem, wanted):
            results.append(result)
            print(f"{result.problem}: {result.tried} broken, {len(result.missed)} wrong and not noticed")
            for line in result.missed:
                print(f"   NOT NOTICED {line}")
            for line in result.same if args.verbose else []:
                print(f"   never differs {line}")
    missed = sum(len(result.missed) for result in results)
    print(
        f"\n{sum(result.tried for result in results)} broken solutions, {missed} wrong and not noticed by a test, "
        f"{sum(len(result.same) for result in results)} the same on {RANDOM_INPUTS} random inputs"
    )
    return 1 if missed else 0


if __name__ == "__main__":
    raise SystemExit(main())
