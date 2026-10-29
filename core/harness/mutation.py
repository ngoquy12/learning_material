"""Đo độ mạnh của bộ test bằng bản cài sai (mutation testing) cho dự án Python.

Từ mã của đáp án mẫu, sinh tối đa `max_mutants` bản cài sai, mỗi bản đổi đúng một chỗ trên cây cú pháp (so sánh `<` thành `<=`,
`+` thành `-`, `and` thành `or`, hằng số n thành n+1, bỏ `not`...). Mỗi bản được chạy với chính bộ test trong một thư mục tạm; test
"bắt" được bản cài sai khi có ít nhất một test đỏ (hoặc chạy quá thời gian). Bộ test đạt khi bắt được tối thiểu `threshold` số bản.
Một số bản cài sai có thể cho kết quả y hệt đáp án nên ngưỡng không đặt 100%. Không gọi model, không ghi vào thư mục gốc.
"""
from __future__ import annotations

import ast
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

DEFAULT_MAX_MUTANTS = 10
# Bản cài sai tương đương (ví dụ `x < low` thành `x <= low` khi kết quả bằng nhau) thường chiếm 20-30%: ngưỡng 60%.
DEFAULT_THRESHOLD = 0.6
MUTANT_TIMEOUT_S = 20

_CMP_SWAP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
             ast.In: ast.NotIn, ast.NotIn: ast.In}
_BIN_SWAP = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Add, ast.FloorDiv: ast.Mult, ast.Mod: ast.FloorDiv}
_SYMBOL = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!=", ast.In: "in",
           ast.NotIn: "not in", ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.FloorDiv: "//", ast.Mod: "%",
           ast.And: "and", ast.Or: "or"}


@dataclass
class Mutant:
    file: str
    line: int
    description: str
    source: str


def _is_docstring(node: ast.AST, parents: dict) -> bool:
    parent = parents.get(node)
    return isinstance(parent, ast.Expr) and isinstance(parents.get(parent), (ast.FunctionDef, ast.ClassDef, ast.Module, ast.AsyncFunctionDef))


def _enclosing_names(node: ast.AST, parents: dict) -> List[str]:
    names = []
    while node in parents:
        node = parents[node]
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.append(node.name)
    return names


def _sites(tree: ast.AST, only: Optional[set] = None) -> List[Tuple[ast.AST, str]]:
    """Các chỗ có thể đổi, theo thứ tự xuất hiện: (nút, loại). `only`: chỉ lấy chỗ nằm trong hàm/lớp có tên thuộc tập này
    (hàm mà test gọi tới), để không đổi mã nền dùng chung mà bài này không kiểm."""
    parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
    found: List[Tuple[ast.AST, str]] = []
    for node in ast.walk(tree):
        if only is not None and not set(_enclosing_names(node, parents)) & only:
            continue
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in _CMP_SWAP:
            found.append((node, "cmp"))
        elif isinstance(node, (ast.BinOp, ast.AugAssign)) and type(node.op) in _BIN_SWAP:
            found.append((node, "bin"))
        elif isinstance(node, ast.BoolOp):
            found.append((node, "bool"))
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            found.append((node, "not"))
        elif (isinstance(node, ast.Constant) and type(node.value) is int and not _is_docstring(node, parents)
              and not isinstance(parents.get(node), ast.arguments)):
            found.append((node, "int"))
        elif (isinstance(node, (ast.Assign, ast.AugAssign, ast.Expr)) and not _is_docstring(getattr(node, "value", None), parents)
              and isinstance(parents.get(node), (ast.FunctionDef, ast.AsyncFunctionDef, ast.For, ast.While, ast.If, ast.With))
              and not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant))):
            found.append((node, "stmt"))  # bỏ sót một câu lệnh (quên cập nhật trạng thái, quên gọi hàm)
    return sorted(found, key=lambda s: (getattr(s[0], "lineno", 0), getattr(s[0], "col_offset", 0)))


def _apply(source: str, index: int, only: Optional[set] = None) -> Optional[Tuple[int, str, str]]:
    """Đổi chỗ thứ `index`; trả (dòng, mô tả, mã mới) hoặc None."""
    tree = ast.parse(source)
    sites = _sites(tree, only)
    if index >= len(sites):
        return None
    node, kind = sites[index]
    line = getattr(node, "lineno", 0)
    if kind == "cmp":
        old = type(node.ops[0]); node.ops[0] = _CMP_SWAP[old](); desc = f"`{_SYMBOL[old]}` thành `{_SYMBOL[type(node.ops[0])]}`"
    elif kind == "bin":
        old = type(node.op); node.op = _BIN_SWAP[old](); desc = f"`{_SYMBOL[old]}` thành `{_SYMBOL[type(node.op)]}`"
    elif kind == "bool":
        old = type(node.op); node.op = ast.Or() if old is ast.And else ast.And(); desc = f"`{_SYMBOL[old]}` thành `{_SYMBOL[type(node.op)]}`"
    elif kind == "not":
        parent_tree = tree
        for parent in ast.walk(parent_tree):
            for field, value in ast.iter_fields(parent):
                if value is node:
                    setattr(parent, field, node.operand)
                elif isinstance(value, list) and node in value:
                    value[value.index(node)] = node.operand
        desc = "bỏ `not`"
    elif kind == "stmt":
        for parent in ast.walk(tree):
            for field, value in ast.iter_fields(parent):
                if isinstance(value, list) and node in value:
                    value[value.index(node)] = ast.Pass()
        desc = f"bỏ câu lệnh `{ast.unparse(node)[:50]}`"
    else:
        desc = f"hằng số {node.value} thành {node.value + 1}"; node.value = node.value + 1
    return line, desc, ast.unparse(tree)


def _is_test_file(path: Path, rel: str) -> bool:
    return path.name.startswith("test_") or path.name == "conftest.py" or "/tests/" in f"/{rel}"


def _tested_names(project: Path) -> Optional[set]:
    """Tên (hàm, lớp, phương thức) xuất hiện trong các tệp test; None nếu không đọc được test nào."""
    names: set = set()
    found = False
    for path in Path(project).rglob("*.py"):
        if not _is_test_file(path, path.relative_to(project).as_posix()):
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            continue
        found = True
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                names.add(node.id)
            elif isinstance(node, ast.Attribute):
                names.add(node.attr)
            elif isinstance(node, ast.alias):
                names.add(node.asname or node.name)
    return names if found else None


def generate_mutants(project: Path, max_mutants: int = DEFAULT_MAX_MUTANTS) -> List[Mutant]:
    """Tối đa `max_mutants` bản cài sai rải đều trên các chỗ có thể đổi, chỉ trong hàm/lớp mà test gọi tới (không tính tệp test)."""
    candidates: List[Tuple[str, int]] = []
    sources = {}
    tested = _tested_names(Path(project))
    for path in sorted(Path(project).rglob("*.py")):
        rel = path.relative_to(project).as_posix()
        if path.name.startswith("test_") or path.name == "conftest.py" or "/tests/" in f"/{rel}":
            continue
        try:
            text = path.read_text(encoding="utf-8")
            count = len(_sites(ast.parse(text), tested))
        except (SyntaxError, UnicodeDecodeError):
            continue
        sources[rel] = text
        candidates += [(rel, i) for i in range(count)]
    if not candidates:
        return []
    step = max(1, len(candidates) // max_mutants)
    picked = candidates[::step][:max_mutants]
    mutants: List[Mutant] = []
    for rel, index in picked:
        applied = _apply(sources[rel], index, tested)
        if applied:
            line, desc, new_source = applied
            mutants.append(Mutant(rel, line, desc, new_source))
    return mutants


def _killed(project: Path, mutant: Mutant) -> bool:
    work = Path(tempfile.mkdtemp(prefix="mutant_"))
    try:
        proj = work / "p"
        shutil.copytree(project, proj, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        (proj / mutant.file).write_text(mutant.source, encoding="utf-8")
        try:
            proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider"], cwd=proj,
                                  capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=MUTANT_TIMEOUT_S,
                                  env={**__import__("os").environ, "PYTHONDONTWRITEBYTECODE": "1"})
        except subprocess.TimeoutExpired:
            return True
        return proc.returncode != 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


def mutation_findings(project: Path, max_mutants: int = DEFAULT_MAX_MUTANTS, threshold: float = DEFAULT_THRESHOLD) -> Tuple[List[str], dict]:
    """Lỗi (nếu bộ test yếu) và chi tiết {total, killed, survivors}. `project` chứa cả mã và test (test chạy được bằng pytest)."""
    mutants = generate_mutants(Path(project), max_mutants)
    if len(mutants) < 3:
        return [], {"total": len(mutants), "killed": len(mutants), "survivors": []}
    survivors = [m for m in mutants if not _killed(Path(project), m)]
    killed = len(mutants) - len(survivors)
    detail = {"total": len(mutants), "killed": killed, "survivors": [f"{m.file}:{m.line} {m.description}" for m in survivors]}
    if killed / len(mutants) >= threshold:
        return [], detail
    listed = "; ".join(detail["survivors"][:5])
    return [f"Bộ test chỉ bắt được {killed}/{len(mutants)} bản cài sai (cần ít nhất {int(threshold * 100)}%). Bản cài sai vẫn qua hết "
            f"test: {listed}. Thêm test kiểm giá trị chính xác ở các chỗ này (trường hợp biên, điều kiện so sánh, giá trị đầu/cuối)"], detail
