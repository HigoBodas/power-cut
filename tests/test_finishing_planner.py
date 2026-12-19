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


from hypecut.finishing.planner import ESTILOS


def test_estilo_cinema_abre_com_whip_e_foco():
    acoes = plan(_clips(20), FPS, "viral", seed=1, style="cinema")
    trans = _trans(acoes)
    assert trans and trans[0].clip_index == 0 and trans[0].name == "PFX Whip Pan"
    assert any(a.kind == "effect" and a.clip_index == 0 and a.name == "PFX Foco Revelação" for a in acoes)
    assert any(a.kind == "look" and a.clip_index == -1 and a.name == "PFX Cinema Frio" for a in acoes)
    assert {a.name for a in trans} <= set(ESTILOS["cinema"]["transicoes"])


def test_cinema_whip_e_foco_em_toda_intensidade():
    for inten in ("sutil", "viral", "insano"):
        acoes = plan(_clips(20), FPS, inten, seed=3, style="cinema")
        assert _trans(acoes)[0].name == "PFX Whip Pan" and _trans(acoes)[0].clip_index == 0
        assert any(a.name == "PFX Foco Revelação" and a.clip_index == 0 for a in acoes)


def test_cinema_clipe_unico_nao_quebra():
    acoes = plan(_clips(1), FPS, style="cinema")
    assert not _trans(acoes)


def test_breakdown_one_frame_so_na_batida_e_nao_seguido():
    clips = _clips(40, energia=0.9)
    batidas = [c.start for c in clips[::2]]
    acoes = plan(clips, FPS, "insano", beats=batidas, seed=2, style="breakdown")
    one = sorted(a.clip_index for a in acoes if a.name == "PFX One Frame")
    assert one and all(clips[i].start in batidas for i in one)
    assert all(b - a > 1 for a, b in zip(one, one[1:]))
    assert not any(a.kind == "effect" and a.clip_index in one and a.name != "PFX One Frame" for a in acoes)


def test_breakdown_usa_so_nomes_do_estilo():
    acoes = plan(_clips(40, energia=0.9), FPS, "insano", seed=4, style="breakdown")
    cfg = ESTILOS["breakdown"]
    assert {a.name for a in _trans(acoes)} <= set(cfg["transicoes"])
    assert {a.name for a in acoes if a.kind == "effect"} <= set(cfg["impacto"]) | set(cfg["calmo"]) | {"PFX One Frame"}


def test_viral_e_o_padrao():
    assert plan(_clips(30), FPS, seed=5) == plan(_clips(30), FPS, seed=5, style="viral")


def test_estilo_desconhecido():
    import pytest
    with pytest.raises(ValueError):
        plan(_clips(3), FPS, style="xyz")


def test_estilos_so_usam_itens_registrados():
    import os
    from hypecut.finishing import planner
    from powerfx import registro, cinema, breakdown, transicoes, efeitos  # noqa: F401 (registram)
    for nome, cfg in planner.ESTILOS.items():
        assert set(cfg["transicoes"]) <= set(registro.TRANSICOES), nome
        assert set(cfg["impacto"]) <= set(registro.EFEITOS), nome
        assert set(cfg["calmo"]) <= set(registro.EFEITOS), nome
        if cfg["look"]:
            raiz = os.path.dirname(os.path.dirname(os.path.abspath(registro.__file__)))
            assert os.path.isfile(os.path.join(raiz, "powerfx", "lut", cfg["look"] + ".cube")), nome


def test_sem_transicao_em_vao_entre_clipes():
    clips = [Clip(0, 0, 48), Clip(1, 60, 108), Clip(2, 108, 156)]  # vão entre 0 e 1
    acoes = _trans(plan(clips, 24, "insano", seed=1))
    assert all(a.clip_index != 0 for a in acoes)
    assert any(a.clip_index == 1 for a in acoes)


def test_cinema_nao_forca_whip_em_vao():
    clips = [Clip(0, 0, 48), Clip(1, 60, 108)]
    assert _trans(plan(clips, 24, "viral", style="cinema")) == []
