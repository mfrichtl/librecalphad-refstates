"""
The refdata module contains pure-element reference state data.
"""

from collections import OrderedDict
import json
import importlib.resources as impresources
import math
from libreCalphad.models.energy import create_espei_custom_refstate_stable
import os
from pycalphad.io.tdb import _sympify_string
from pycalphad import variables as v
import symengine as se


def _shorten_sympy_floats(sympy_expression, precision=6):
    # Sympy defaults to representing numbers with too much precision for reflowing the text
    # to a TDB file. This function recurses through the Sympy terms and simplifies the
    # floats to reduce precision.
    recursed_args = []
    # print(sympy_expression)
    # print(type(sympy_expression))
    if isinstance(sympy_expression, se.Piecewise):
        # Assuming args alternate in expr, cond pairs:
        for i in range(len(sympy_expression.args) - 1):
            if i % 2 > 0:  # odd number should be a condition
                recursed_args.append(
                    (
                        _shorten_sympy_floats(sympy_expression.args[i - 1]),
                        sympy_expression.args[i],
                    )
                )
        print(sympy_expression)
        print(se.Piecewise(*recursed_args))
        return se.Piecewise(*recursed_args)
    elif isinstance(sympy_expression, se.Add):
        if len(sympy_expression.args) > 0:
            for arg in sympy_expression.args:
                recursed_args.append(_shorten_sympy_floats(arg))
            return se.Add(*recursed_args)
        else:
            return sympy_expression
    elif isinstance(sympy_expression, se.Mul):
        for arg in sympy_expression.args:
            recursed_args.append(_shorten_sympy_floats(arg))
        return se.Mul(*recursed_args)
    elif isinstance(sympy_expression, (se.Float, se.Integer, se.RealDouble)):
        return se.RealDouble(round(float(sympy_expression), precision))
    elif isinstance(sympy_expression, se.Rational):
        return se.RealDouble(round(float(sympy_expression), precision))
    elif isinstance(sympy_expression, se.Pow):
        if str(sympy_expression.args[0]) == "E":  # exp
            return se.exp(_shorten_sympy_floats(sympy_expression.args[1]))
        else:
            for arg in sympy_expression.args:
                recursed_args.append(_shorten_sympy_floats(arg))
            return se.Pow(*recursed_args)
    elif isinstance(sympy_expression, se.Symbol):
        return sympy_expression
    elif isinstance(sympy_expression, se.log):
        for arg in sympy_expression.args:
            recursed_args.append(_shorten_sympy_floats(arg))
        return se.log(*recursed_args)
    elif isinstance(sympy_expression, se.And):
        for arg in sympy_expression.args:
            recursed_args.append(_shorten_sympy_floats(arg))
        return se.And(*recursed_args)
    elif isinstance(sympy_expression, (se.StrictLessThan, se.LessThan)):
        return sympy_expression
    elif any([str(sympy_expression) == "True", str(sympy_expression) == "False"]):
        return sympy_expression
    else:
        raise NotImplementedError(
            f"Recurse function not implemented for {type(sympy_expression)}. File a complaint!"
        )


def _build_reference(key, model):
    if "gibbs_intervals" not in model:
        return create_espei_custom_refstate_stable(model)

    # These branches already contain the complete occupied endmember Gibbs energy.
    intervals = model["gibbs_intervals"]
    if set(model) != {"gibbs_intervals"} or not isinstance(intervals, list) or not intervals:
        raise ValueError(f"{key}: gibbs_intervals must be a nonempty, standalone block")

    branches = []
    previous_upper = None
    for row in intervals:
        if not isinstance(row, dict) or set(row) != {"lower", "upper", "expression"}:
            raise ValueError(f"{key}: each Gibbs interval needs lower, upper, and expression")
        lower, upper, text = row["lower"], row["upper"], row["expression"]
        if (any(type(bound) not in (int, float) or not math.isfinite(bound)
                for bound in (lower, upper))
                or not 0 <= lower < upper
                or (previous_upper is not None and lower != previous_upper)):
            raise ValueError(f"{key}: Gibbs intervals must be finite, increasing, and contiguous")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"{key}: Gibbs interval expression must be nonempty text")
        # Use the same expression parser as the thermodynamic XML reader.
        try:
            expression = _sympify_string(f"({text})+0").xreplace({se.Symbol("T"): v.T})
        except (RuntimeError, SyntaxError, ValueError) as exc:
            raise ValueError(f"{key}: could not parse a finite Gibbs branch") from exc
        if (expression.free_symbols - {v.T}
                or expression.atoms(se.Piecewise, se.FunctionSymbol, type(se.oo),
                                    type(-se.oo), type(se.zoo), type(se.nan))):
            raise ValueError(f"{key}: expected an explicit finite Gibbs branch in T only")
        branches.append((expression, se.And(lower <= v.T, v.T < upper)))
        previous_upper = upper
    return se.Piecewise(*branches, (0, True))


# Just hard code it in for now
_LCRefState_json = impresources.files("refstate") / "LCRefstates.json"
if os.path.exists(_LCRefState_json):
    with open(_LCRefState_json, "r") as f:
        refstate_dict = json.load(f)
else:
    refstate_dict = {}
_LCSER_json = impresources.files("refstate") / "LCSERparams.json"
with open(_LCSER_json, "r") as f:
    ser_dict = json.load(f)

# # These are truncated versions of SGTE91. They are not correct and just here for an example.
# # These functions form GHSER<ELEMENT> names, e.g. GHERAG and GHSERAL, which are used in the lattice stabilities later.
LCRefStateStable = OrderedDict([])
LCRefState = OrderedDict([])
LCRefStateSER = OrderedDict([])
for key, value in list(refstate_dict.items()):
    if len(key.split("-")) == 1:
        # Should go into the stable dictionary
        LCRefStateStable[key] = _build_reference(key, value)
    elif len(key.split("-")) == 2:
        # Lattice stability key
        element = key.split("-")[0]
        phase = key.split("-")[1]
        if isinstance(value, str):
            if value.startswith("GHSER"):
                LCRefState[(element, phase)] = se.Piecewise(
                    (se.Symbol(value), se.And(v.T < 10000.0, v.T > 0)),
                    (0, True),
                )
        else:
            LCRefState[(element, phase)] = _build_reference(key, value)
for key, value in list(ser_dict.items()):
    LCRefStateSER[key] = value
