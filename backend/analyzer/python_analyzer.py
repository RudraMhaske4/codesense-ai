
import ast
from pathlib import Path


class FunctionComplexityVisitor(ast.NodeVisitor):
    """
    Calculates cyclomatic complexity for one function.

    Nested functions, classes and lambdas are treated as
    separate scopes and are not included in the parent score.
    """

    def __init__(self):
        self.complexity = 1

    def visit_FunctionDef(self, node):
        # Do not include nested function bodies.
        return

    def visit_AsyncFunctionDef(self, node):
        # Do not include nested async function bodies.
        return

    def visit_ClassDef(self, node):
        # Do not include class method bodies.
        return

    def visit_Lambda(self, node):
        # Lambda expressions are separate scopes.
        return

    def visit_If(self, node):
        self.complexity += 1
        self.generic_visit(node)

    def visit_For(self, node):
        self.complexity += 1
        self.generic_visit(node)

    def visit_AsyncFor(self, node):
        self.complexity += 1
        self.generic_visit(node)

    def visit_While(self, node):
        self.complexity += 1
        self.generic_visit(node)

    def visit_ExceptHandler(self, node):
        self.complexity += 1
        self.generic_visit(node)

    def visit_IfExp(self, node):
        self.complexity += 1
        self.generic_visit(node)

    def visit_BoolOp(self, node):
        self.complexity += len(node.values) - 1
        self.generic_visit(node)

    def visit_comprehension(self, node):
        # Count each comprehension loop and its conditions.
        self.complexity += 1
        self.complexity += len(node.ifs)
        self.generic_visit(node)

    def visit_Match(self, node):
        # Each additional match case introduces another path.
        self.complexity += max(0, len(node.cases) - 1)
        self.generic_visit(node)


class PythonAnalyzer:

    def __init__(self, file_path):
        self.file_path = Path(file_path)

    def calculate_complexity(self, function_node):
        visitor = FunctionComplexityVisitor()

        # Visit only the body of the current function.
        for statement in function_node.body:
            visitor.visit(statement)

        return visitor.complexity

    def calculate_argument_count(self, function_node):
        arguments = function_node.args

        count = (
            len(arguments.posonlyargs)
            + len(arguments.args)
            + len(arguments.kwonlyargs)
        )

        if arguments.vararg:
            count += 1

        if arguments.kwarg:
            count += 1

        # Do not count self or cls as regular parameters.
        positional = arguments.posonlyargs + arguments.args

        if positional and positional[0].arg in ("self", "cls"):
            count -= 1

        return count

    def analyze_function(self, node):
        complexity = self.calculate_complexity(node)

        function_length = (
            node.end_lineno - node.lineno + 1
        )

        argument_count = self.calculate_argument_count(node)

        return {
            "name": node.name,
            "arguments": argument_count,
            "complexity": complexity,
            "length": function_length
        }

    def analyze(self):
        source_code = self.file_path.read_text(
            encoding="utf-8"
        )

        tree = ast.parse(
            source_code,
            filename=str(self.file_path)
        )

        functions = []
        classes = []
        imports = []

        for node in ast.walk(tree):

            if isinstance(
                node,
                (ast.FunctionDef, ast.AsyncFunctionDef)
            ):
                functions.append(
                    self.analyze_function(node)
                )

            elif isinstance(node, ast.ClassDef):
                classes.append(node.name)

            elif isinstance(node, ast.Import):
                for name in node.names:
                    imports.append(name.name)

            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imports.append(node.module)

        lines_of_code = len(
            source_code.splitlines()
        )

        return {
            "file": self.file_path.name,
            "lines_of_code": lines_of_code,
            "functions": functions,
            "classes": classes,
            "imports": imports
        }
