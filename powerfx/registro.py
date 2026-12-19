"""Registro da biblioteca POWER FX e peças comuns."""
from powerfx.hmlua import O, I, IE, IS, tool, uc_number, pub, clamp01, hexrgb  # noqa: F401

TRANSICOES: dict = {}
EFEITOS: dict = {}
TITULOS: dict = {}

COR = {
    "azul": hexrgb("#0643b1"),
    "azul_claro": hexrgb("#5ec6ff"),
    "laranja": hexrgb("#ff8a1f"),
    "branco": (1.0, 1.0, 1.0),
}

W, H = 1920, 1080  # templates usam UseFrameFormatSettings=1, então seguem a timeline


def _registrar(alvo, nome):
    def deco(fn):
        alvo[nome] = fn
        return fn
    return deco


def transicao(nome):
    return _registrar(TRANSICOES, nome)


def efeito(nome):
    return _registrar(EFEITOS, nome)


def titulo(nome):
    return _registrar(TITULOS, nome)


def p_transicao():
    """Progresso 0..1 da transição: numa transição Fusion a comp dura o tempo da transição."""
    return clamp01("time/max(comp.RenderEnd,1)")


def pico(p):
    """0 nas pontas, 1 no meio. O parser de expressões do Fusion usa radianos."""
    return f"sin(3.14159265*{p})"
