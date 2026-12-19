"""Serializador de tabelas Lua para arquivos .setting do Fusion (DaVinci Resolve).

Peças:
  T("TextPlus", {...})  -> TextPlus { ... }
  O({...})              -> ordered() { ... }
  L("texto cru")        -> texto como está
  I(valor) / IE(expr) / IS(op, src) -> Input { ... }
"""
import re

IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class L:
    def __init__(self, s):
        self.s = s


class T:
    """Construtor tipado: Nome { ... }"""

    def __init__(self, name, body):
        self.name = name
        self.body = body


class O(dict):
    """ordered() { ... } (mantém a ordem de inserção)."""


def _key(k):
    if isinstance(k, int):
        return f"[{k}]"
    if IDENT.match(k):
        return k
    return '["' + k + '"]'


def _num(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    r = repr(float(v))
    return r


def _str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def lua(v, ind=0):
    pad = "\t" * ind
    pad1 = "\t" * (ind + 1)
    if isinstance(v, L):
        return v.s
    if isinstance(v, bool) or isinstance(v, (int, float)):
        return _num(v)
    if isinstance(v, str):
        return _str(v)
    if isinstance(v, T):
        return v.name + " " + lua(v.body, ind)
    if isinstance(v, (tuple, list)):
        return "{ " + ", ".join(lua(x, ind + 1) for x in v) + " }"
    if isinstance(v, dict):
        prefix = "ordered() " if isinstance(v, O) else ""
        if not v:
            return prefix + "{ }"
        lines = [pad1 + _key(k) + " = " + lua(x, ind + 1) + "," for k, x in v.items()]
        return prefix + "{\n" + "\n".join(lines) + "\n" + pad + "}"
    raise TypeError(type(v))


# ---------- atalhos de Input ----------

def I(value):
    return T("Input", {"Value": value})


def IE(expr):
    return T("Input", {"Expression": expr})


def IS(op, src="Output"):
    return T("Input", {"SourceOp": op, "Source": src})


def tool(kind, inputs, pos=(0, 0), user=None, extra=None):
    body = {"CtrlWZoom": False, "Inputs": inputs, "ViewInfo": T("OperatorInfo", {"Pos": pos})}
    if user:
        body["UserControls"] = user
    if extra:
        body.update(extra)
    return T(kind, body)


def uc_number(name, default, lo=0, hi=1, integer=False, page="Controls", visible=True):
    d = {
        "LINKS_Name": name,
        "LINKID_DataType": "Number",
        "INPID_InputControl": "SliderControl",
        "INP_Default": default,
        "INP_MinScale": lo,
        "INP_MaxScale": hi,
        "ICS_ControlPage": page,
    }
    if integer:
        d["INP_Integer"] = True
    if not visible:
        d["IC_Visible"] = False
    return d


def uc_check(name, default, page="Controls"):
    return {
        "LINKS_Name": name,
        "LINKID_DataType": "Number",
        "INPID_InputControl": "CheckboxControl",
        "INP_Integer": True,
        "INP_Default": default,
        "ICS_ControlPage": page,
    }


def macro(name, tools, inputs, output_op, output_src="Output", main_input=None, kind="MacroOperator"):
    ins = O()
    if main_input:
        ins["MainInput1"] = T("InstanceInput", {"SourceOp": main_input[0], "Source": main_input[1]})
    for i, inp in enumerate(inputs, 1):
        ins[f"Input{i}"] = T("InstanceInput", inp)
    body = {
        "CtrlWZoom": False,
        "NameSet": True,
        "Inputs": ins,
        "Outputs": {"MainOutput1": T("InstanceOutput", {"SourceOp": output_op, "Source": output_src})},
        "ViewInfo": T("GroupInfo", {"Pos": (0, 0)}),
        "Tools": tools,
    }
    top = {"Tools": O({name: T(kind, body)}), "ActiveTool": name}
    return lua(top) + "\n"


# ---------- instance inputs ----------

def pub(op, src, name, default=None, group=None, page=None, **kw):
    d = {"SourceOp": op, "Source": src, "Name": name}
    if default is not None:
        if isinstance(default, (tuple, list)):
            d["DefaultX"], d["DefaultY"] = default
        else:
            d["Default"] = default
    if group is not None:
        d["ControlGroup"] = group
    if page:
        d["Page"] = page
    d.update(kw)
    return d


def pub_color(op, prefix, name, rgb, group, suffix="", alpha=None):
    out = []
    for ch, v in zip(("Red", "Green", "Blue"), rgb):
        out.append(pub(op, f"{prefix}{ch}{suffix}", name, v, group=group))
    if alpha is not None:
        out.append(pub(op, f"{prefix}Alpha{suffix}", name, alpha, group=group))
    return out


# ---------- easing em expressões do Fusion ----------

def clamp01(x):
    return f"min(max({x},0),1)"


def prog(start, dur):
    return clamp01(f"(time-({start}))/max({dur},1)")


def e_out_cubic(p):
    return f"(1-pow(1-{p},3))"


def e_in_cubic(p):
    return f"pow({p},3)"


def e_in_out(p):
    return f"iif({p}<0.5,4*pow({p},3),1-pow(-2*{p}+2,3)/2)"


def e_out_back(p, s=1.9):
    # 0 -> ~1.1 -> 1 (pop com sobressalto)
    return f"(1+{s + 1}*pow({p}-1,3)+{s}*pow({p}-1,2))"


def e_out_expo(p):
    return f"iif({p}>=1,1,1-pow(2,-10*{p}))"


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(round(int(h[i:i + 2], 16) / 255, 4) for i in (0, 2, 4))
