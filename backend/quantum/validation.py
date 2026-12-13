"""Static pre-execution checks for candidate programs.

This is a conservative Python subset that rejects obviously unsafe or
out-of-scope code *before* it reaches a worker. It is NOT a security sandbox:
OS-level isolation (the Docker worker) remains mandatory for generated code.

The allowlists are intentionally broad enough to accept the idiomatic Qiskit
that language models usually write (numpy, registers, helper functions,
comprehensions), so that benchmark failures reflect real quantum or API errors
rather than validator strictness.
"""

import ast
import difflib
import importlib

from .catalog import CATALOG

# QuantumCircuit / register members that exist in the installed Qiskit 2.x API.
CIRCUIT_MEMBERS = set(
    """
    x y z h s sdg t tdg id rx ry rz p u sx sxdg r rv
    cx cy cz ch cp cs csdg csx crx cry crz cu ccx ccz rccx rcccx
    mcx mcp mcrx mcry mcrz swap iswap cswap dcx ecr rxx ryy rzz rzx
    barrier measure measure_all reset inverse if_test while_loop for_loop
    append compose tensor num_qubits num_clbits qubits clbits width depth size
    add_register global_phase power control to_gate to_instruction copy name
    else_ count_ops data
    """.split()
)

# Members removed from current Qiskit. Using them is an API-compatibility error,
# not a safety problem, so they receive a dedicated failure category.
REMOVED_MEMBERS = {
    "c_if": "Instruction.c_if was removed in Qiskit 2.0; use QuantumCircuit.if_test.",
    "cnot": "QuantumCircuit.cnot was removed; use cx.",
    "toffoli": "QuantumCircuit.toffoli was removed; use ccx.",
    "fredkin": "QuantumCircuit.fredkin was removed; use cswap.",
    "mct": "QuantumCircuit.mct was removed; use mcx.",
    "i": "QuantumCircuit.i was removed; use id.",
    "u1": "QuantumCircuit.u1 was removed; use p.",
    "u2": "QuantumCircuit.u2 was removed; use u.",
    "u3": "QuantumCircuit.u3 was removed; use u.",
    "cu1": "QuantumCircuit.cu1 was removed; use cp.",
    "cu3": "QuantumCircuit.cu3 was removed; use cu.",
    "squ": "QuantumCircuit.squ was removed.",
    "snapshot": "QuantumCircuit.snapshot was removed; use Aer save instructions.",
    "bind_parameters": "bind_parameters was removed; use assign_parameters.",
    "qasm": "QuantumCircuit.qasm was removed; use qiskit.qasm2.dumps.",
}
REMOVED_IMPORTS = {
    ("qiskit", "execute"): "qiskit.execute was removed; the evaluator runs circuits.",
    ("qiskit", "Aer"): "Import Aer from qiskit_aer; the evaluator runs circuits.",
    ("qiskit", "BasicAer"): "BasicAer was removed from Qiskit.",
    ("qiskit", "IBMQ"): "IBMQ was removed from Qiskit.",
}

MATH_MEMBERS = set(
    "pi tau e sin cos tan asin acos atan atan2 sqrt exp log log2 floor ceil isclose".split()
)
NUMPY_MEMBERS = set(
    """
    pi e sin cos tan arcsin arccos arctan arctan2 sqrt exp log log2 abs floor
    ceil array zeros ones arange linspace isclose round
    """.split()
)
STRING_MEMBERS = {"zfill", "format", "index", "count"}

# from-imports: module -> permitted names.
IMPORTS = {
    "qiskit": {"QuantumCircuit", "QuantumRegister", "ClassicalRegister"},
    "qiskit.circuit": {"QuantumCircuit", "QuantumRegister", "ClassicalRegister"},
    "qiskit.circuit.library": set(
        """
        XGate YGate ZGate HGate SGate SdgGate TGate TdgGate PhaseGate RXGate
        RYGate RZGate CXGate CYGate CZGate CHGate CPhaseGate CCXGate SwapGate
        CSwapGate MCXGate MCPhaseGate QFT QFTGate
        """.split()
    ),
    "math": MATH_MEMBERS,
    "numpy": NUMPY_MEMBERS,
}
# plain imports: module -> permitted aliases.
MODULES = {"math": {"math"}, "numpy": {"numpy", "np"}}

BUILTINS = set(
    """
    range len min max abs int float list tuple enumerate zip sum reversed
    round bin format str pow bool divmod sorted any all
    """.split()
)

# Names that only resolve when imported; used for static missing-import checks.
IMPORTABLE = (
    {"QuantumCircuit", "QuantumRegister", "ClassicalRegister", "np", "numpy", "math"}
    | MATH_MEMBERS
    | IMPORTS["qiskit.circuit.library"]
)

NODES = set(
    """
    Module Import ImportFrom alias FunctionDef arguments arg Assign AugAssign
    AnnAssign Return Expr If For While Break Continue With withitem Tuple List
    Dict Set Subscript Slice Starred Call Attribute Name Load Store Del Constant
    BinOp UnaryOp Compare BoolOp IfExp ListComp GeneratorExp comprehension
    JoinedStr FormattedValue Add Sub Mult Div FloorDiv Pow Mod BitAnd BitOr
    BitXor LShift RShift Invert UAdd USub Not And Or Eq NotEq Lt LtE Gt GtE In
    NotIn Is IsNot Pass keyword
    """.split()
)

def _import_problem(module, name):
    """Explain why `from module import name` is rejected, in terms a model can act on.

    Distinguishes names that do not exist in the installed Qiskit (hallucinated
    APIs, e.g. qiskit.circuit.library.RZ) from real names outside the allowlist.
    """
    allowed = sorted(IMPORTS.get(module, set()))
    try:
        exists = hasattr(importlib.import_module(module), name)
    except ImportError:
        return f"Module {module} does not exist in the installed Qiskit."
    if not exists:
        aliases = {
            "CNOT": "CXGate", "CNOTGate": "CXGate", "Toffoli": "CCXGate",
            "ToffoliGate": "CCXGate", "Fredkin": "CSwapGate", "SWAP": "SwapGate",
            "PauliX": "XGate", "PauliY": "YGate", "PauliZ": "ZGate", "Hadamard": "HGate",
        }
        if name in aliases:
            return f"{module} has no name '{name}'; it does not exist in the installed Qiskit. Did you mean {aliases[name]}?"
        hint = difflib.get_close_matches(name + "Gate", allowed, n=1, cutoff=0.6)
        hint = hint or difflib.get_close_matches(name, allowed, n=1, cutoff=0.5)
        suggestion = f" Did you mean {hint[0]}?" if hint else ""
        return f"{module} has no name '{name}'; it does not exist in the installed Qiskit.{suggestion}"
    return (
        f"{module}.{name} exists but is outside the evaluator's allowed imports. "
        "Use QuantumCircuit methods such as h, cx, rz instead."
    )


UNSAFE = "Invalid or unsafe generated code"
API = "Unsupported or deprecated Qiskit API"


def validate(task_id, code):
    task = CATALOG[task_id]
    out = dict(
        passed=False,
        syntax_valid=False,
        import_valid=False,
        api_compatible=False,
        signature_valid=False,
        category=None,
        error=None,
    )

    def fail(category, message):
        result = dict(out, category=category, error=message)
        if category == API:
            result["api_compatible"] = False
        return result

    if not isinstance(code, str) or not code.strip():
        return fail("Python syntax error", "No code was supplied.")
    if len(code.encode("utf-8")) > 32768:
        return fail("Resource limit violation", "Source exceeds 32 KiB.")
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError) as exc:
        return fail("Python syntax error", str(exc)[:500])
    out["syntax_valid"] = True
    nodes = list(ast.walk(tree))
    if len(nodes) > 3000:
        return fail("Resource limit violation", "AST exceeds 3000 nodes.")

    # ---- Imports -------------------------------------------------------
    imported = set()  # names bound by imports
    modules = {}  # alias -> module for plain imports
    for node in nodes:
        if isinstance(node, ast.Import):
            for alias in node.names:
                bound = alias.asname or alias.name
                if alias.name not in MODULES or bound not in MODULES[alias.name]:
                    category = API if alias.name.startswith("qiskit") else UNSAFE
                    return fail(category, f"Unsupported import: {alias.name}.")
                modules[bound] = alias.name
                imported.add(bound)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            for alias in node.names:
                if (module, alias.name) in REMOVED_IMPORTS:
                    return fail(API, REMOVED_IMPORTS[(module, alias.name)])
                if module.startswith(("qiskit.providers.aer", "qiskit.extensions")):
                    return fail(API, f"{module} was removed from Qiskit.")
                if (
                    node.level
                    or alias.name == "*"
                    or (alias.asname and alias.asname.startswith("_"))
                    or alias.name not in IMPORTS.get(module, set())
                ):
                    if module.startswith("qiskit") and alias.name != "*" and not node.level:
                        return fail(API, _import_problem(module, alias.name))
                    return fail(UNSAFE, f"Unsupported import: {module}.{alias.name}.")
                imported.add(alias.asname or alias.name)

    # ---- Function and module structure ---------------------------------
    top_functions = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    defined = {n.name for n in nodes if isinstance(n, ast.FunctionDef)}
    builders = [n for n in top_functions if n.name == "build_circuit"]

    # Names assigned anywhere (variables, loop targets, parameters).
    assigned = {
        n.id
        for n in nodes
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del))
    } | {a.arg for n in nodes if isinstance(n, ast.arguments) for a in n.args}

    for node in nodes:
        if (
            isinstance(node, ast.Name)
            and isinstance(node.ctx, ast.Load)
            and node.id in IMPORTABLE
            and node.id not in imported
            and node.id not in assigned
            and node.id not in defined
        ):
            return fail("Missing import", f"'{node.id}' is used but never imported.")
    if "QuantumCircuit" not in imported:
        return fail("Missing import", "Import QuantumCircuit from qiskit.")
    out.update(import_valid=True, api_compatible=True)

    if len(builders) != 1:
        return fail(
            "Incorrect function signature",
            "Define exactly one top-level build_circuit function.",
        )
    fn = builders[0]
    args = fn.args
    if (
        [a.arg for a in args.args] != task["parameters"]
        or args.kwonlyargs
        or args.posonlyargs
        or args.kwarg
        or args.vararg
        or args.defaults
        or fn.decorator_list
    ):
        return fail("Incorrect function signature", "Expected " + task["signature"])
    out["signature_valid"] = True

    for node in tree.body:
        docstring = (
            isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        )
        if not (
            docstring
            or isinstance(
                node,
                (ast.FunctionDef, ast.Import, ast.ImportFrom, ast.Assign, ast.AnnAssign),
            )
        ):
            return fail(UNSAFE, f"Unsupported module-level statement: {type(node).__name__}.")
        if any(isinstance(n, ast.Call) for n in ast.walk(node)) and not isinstance(
            node, ast.FunctionDef
        ):
            return fail(UNSAFE, "Module-level calls are unavailable; build inside functions.")
    for fn_node in (n for n in nodes if isinstance(n, ast.FunctionDef)):
        if fn_node.decorator_list or fn_node.name.startswith("_"):
            return fail(UNSAFE, "Decorators and private function names are unavailable.")

    # ---- Node, name, attribute and call allowlists ---------------------
    callable_names = BUILTINS | imported | defined
    for node in nodes:
        kind = type(node).__name__
        if kind not in NODES:
            return fail(UNSAFE, f"Unsupported Python syntax: {kind}.")
        if isinstance(node, ast.Name) and node.id.startswith("_"):
            return fail(UNSAFE, "Private and dunder names are unavailable.")
        if isinstance(node, ast.Attribute):
            attr = node.attr
            if attr.startswith("_"):
                return fail(UNSAFE, "Private and dunder attributes are unavailable.")
            if attr in REMOVED_MEMBERS:
                return fail(API, REMOVED_MEMBERS[attr])
            base = node.value.id if isinstance(node.value, ast.Name) else None
            if base in modules:
                allowed = MATH_MEMBERS if modules[base] == "math" else NUMPY_MEMBERS
                if attr not in allowed:
                    return fail(UNSAFE, f"Unsupported {modules[base]} member: {attr}.")
            elif attr not in CIRCUIT_MEMBERS | STRING_MEMBERS:
                return fail(API, f"Unsupported or unknown circuit member: {attr}.")
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                if node.func.id not in callable_names:
                    return fail(UNSAFE, f"Unsupported call: {node.func.id}.")
            elif not isinstance(node.func, ast.Attribute):
                return fail(UNSAFE, "Indirect calls are unavailable.")
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, (str, bytes))
            and len(node.value) > 1024
        ):
            return fail("Resource limit violation", "Literal exceeds size limit.")
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
            # Prevent enormous integer powers such as 10**10**10 in the worker.
            if isinstance(node.right, ast.Constant) and isinstance(
                node.right.value, (int, float)
            ) and abs(node.right.value) > 64:
                return fail("Resource limit violation", "Exponent exceeds limit.")
    return dict(out, passed=True)
