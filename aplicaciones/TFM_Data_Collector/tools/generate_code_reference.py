"""Genera docs/CODIGO.md leyendo el AST, sin importar ni ejecutar el downloader.

Ejecutar desde cualquier directorio con Python >=3.13. Sobrescribe únicamente
la referencia generada. Los docstrings del código son la fuente de verdad.
"""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def describe(node, qualified, lines, source):
    """Añade firma, decoradores y contrato de una clase o función al documento."""
    lines.extend([f"### `{qualified}`", ""])
    if isinstance(node, ast.ClassDef):
        signature = f"class {node.name}"
        if node.bases:
            signature += "(" + ", ".join(ast.unparse(b) for b in node.bases) + ")"
    else:
        signature = f"def {node.name}({ast.unparse(node.args)})"
        if node.returns:
            signature += " -> " + ast.unparse(node.returns)
    decorators = ["@" + ast.unparse(d) for d in node.decorator_list]
    lines.extend(["```python", *decorators, signature, "```", ""])
    doc = ast.get_docstring(node)
    if not doc:
        raise ValueError(f"Falta docstring: {source}:{node.lineno} {qualified}")
    lines.extend(["```text", doc, "```", ""])
    if isinstance(node, ast.ClassDef):
        for child in node.body:
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                describe(child, f"{qualified}.{child.name}", lines, source)
            elif isinstance(child, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id.isupper() for t in child.targets
            ):
                lines.extend(
                    [
                        "Constante de clase:",
                        "",
                        "```python",
                        ast.unparse(child),
                        "```",
                        "",
                    ]
                )


def main():
    """Recorre todos los módulos src, exige docstrings y escribe la referencia."""
    lines = [
        "# Referencia del código",
        "",
        "Contrato operativo: carga inicial en raw. Los componentes históricos de",
        "sustitución/restauración permanecen internos y no tienen comandos en la CLI.",
        "",
        "Generado por `python tools/generate_code_reference.py`. No editar a mano.",
        "",
        "Incluye módulos, clases, métodos privados, propiedades y funciones. Las firmas",
        "sin anotaciones reflejan el código existente; el contrato se explica debajo.",
        "",
    ]
    for path in sorted((ROOT / "src").rglob("*.py")):
        relative = path.relative_to(ROOT)
        tree = ast.parse(path.read_text())
        doc = ast.get_docstring(tree)
        if not doc:
            raise ValueError(f"Falta docstring de módulo: {relative}")
        lines.extend(
            [f"## {relative}", "", f"[Código fuente](../{relative})", "", doc, ""]
        )
        for node in tree.body:
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                describe(node, node.name, lines, relative)
    (ROOT / "docs" / "CODIGO.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
