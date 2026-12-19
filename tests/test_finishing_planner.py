from hypecut.finishing.planner import Clip, plan

FPS = 24.0


def _clips(n, dur=48, energia=0.5):
    return [Clip(i, i * dur, (i + 1) * dur, energia) for i in range(n)]


def _trans(acoes):
    return [a for a in acoes if a.kind == "transition"]


def test_proporcao_por_intensidade():
    clips = _clips(61)
    cortes = 60
    sutil = len(_trans(plan(clips, FPS, "sutil", seed=1)))
    viral = len(_trans(plan(clips, FPS, "viral", seed=1)))
    insano = len(_trans(plan(clips, FPS, "insano", seed=1)))
    assert 5 <= sutil <= 15
    assert 14 <= viral <= 26
    assert 32 <= insano <= 48
    assert sutil < viral < insano < cortes


def test_nunca_repete_transicao_seguida():
    nomes = [a.name for a in _trans(plan(_clips(80), FPS, "insano", seed=3))]
    assert all(a != b for a, b in zip(nomes, nomes[1:]))


def test_clipe_curto_nao_recebe_transicao():
    clips = _clips(10)
    clips[4] = Clip(4, clips[4].start, clips[4].start + 10, 0.5)  # 10 quadros < 0,5 s
    for a in _trans(plan(clips, FPS, "insano", seed=2)):
        assert a.clip_index not in (3, 4)


def test_duracao_limitada_a_40_por_cento_do_menor():
    clips = [Clip(0, 0, 20, 0.5), Clip(1, 20, 200, 0.5)]
    for a in _trans(plan(clips, FPS, "insano", seed=0)):
        assert a.duration <= 8


def test_batida_tem_prioridade():
    clips = _clips(31)
    batidas = [c.end for c in clips[:30:3]]  # 10 cortes na batida
    trans = _trans(plan(clips, FPS, "viral", beats=batidas, seed=5))
    na_batida = sum(1 for a in trans if clips[a.clip_index].end in batidas)
    assert na_batida >= 8


def test_mesma_semente_mesmo_plano_outra_semente_muda():
    clips = _clips(40)
    assert plan(clips, FPS, "viral", seed=7) == plan(clips, FPS, "viral", seed=7)
    assert plan(clips, FPS, "viral", seed=7) != plan(clips, FPS, "viral", seed=8)


def test_push_in_so_em_calmo_e_longo():
    clips = [Clip(0, 0, 24, 0.2), Clip(1, 24, 24 + 96, 0.2), Clip(2, 120, 168, 0.9)]
    efeitos = [a for a in plan(clips, FPS, "viral", seed=0) if a.kind == "effect"]
    for a in efeitos:
        if a.name == "PFX Push-In Lento":
            assert a.clip_index == 1


def test_sutil_sem_impacto_em_vizinhos():
    clips = _clips(40, energia=0.95)
    impacto = {"PFX Zoom Punch", "PFX Tremor", "PFX Flash Exposição", "PFX RGB Split", "PFX Blur de Velocidade"}
    idx = sorted(a.clip_index for a in plan(clips, FPS, "sutil", seed=4) if a.kind == "effect" and a.name in impacto)
    assert all(b - a > 1 for a, b in zip(idx, idx[1:]))


def test_nomes_do_planejador_existem_no_powerfx():
    from hypecut.finishing import planner
    from powerfx import efeitos, transicoes

    assert set(planner.TRANSICOES) <= set(transicoes.NOMES)
    assert set(planner.IMPACTO) | {planner.CALMO} <= set(efeitos.CAMERA)
