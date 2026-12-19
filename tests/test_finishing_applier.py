from hypecut.finishing import applier
from hypecut.finishing.planner import Action


class Item:
    def __init__(self, start, end, aceita_fusion=True, aceita_comp=True):
        self.start, self.end = start, end
        self.aceita_fusion, self.aceita_comp = aceita_fusion, aceita_comp
        self.transicoes, self.comps = [], []

    def GetStart(self):
        return self.start

    def GetEnd(self):
        return self.end

    def GetType(self):
        return "video"

    def GetMediaPoolItem(self):
        return None

    def AddTransition(self, opts):
        if opts["category"] == "fusion" and not self.aceita_fusion:
            return None
        self.transicoes.append(opts)
        return object()

    versao = {"versionType": 0}

    def GetCurrentVersion(self):
        return self.versao

    def SetLUT(self, node, path):
        self.lut = path
        return True

    def ImportFusionComp(self, path):
        if not self.aceita_comp:
            return None
        self.comps.append(path)
        return object()


class Transicao(Item):
    def GetType(self):
        return "transition"


class Timeline:
    def __init__(self, itens, nome="carreata", ocupados=()):
        self.itens = itens
        self.nome = nome
        self.ocupados = set(ocupados)
        self.tentativas = []

    def GetItemListInTrack(self, kind, idx):
        return self.itens if (kind, idx) == ("video", 1) else []

    def GetStartFrame(self):
        return 0

    def GetName(self):
        return self.nome

    def DuplicateTimeline(self, nome):
        self.tentativas.append(nome)
        if "/" in nome or nome in self.ocupados:
            return None
        self.copia = nome
        return Timeline(self.itens)


def test_read_clips_em_quadros_relativos():
    tl = Timeline([Item(0, 48), Item(48, 120)])
    clips, itens = applier.read_clips(tl)
    assert [(c.start, c.end) for c in clips] == [(0, 48), (48, 120)]
    assert len(itens) == 2


def test_read_clips_ignora_transicoes():
    tl = Timeline([Item(0, 48), Transicao(40, 56), Item(48, 120)])
    clips, itens = applier.read_clips(tl)
    assert len(clips) == 2 and all(i.GetType() == "video" for i in itens)


def test_duplicate_usa_sufixo():
    tl = Timeline([Item(0, 10)])
    applier.duplicate(tl)
    assert tl.copia == "carreata · Acabamento"


def test_duplicate_troca_barra_no_nome():
    tl = Timeline([Item(0, 10)], nome="carreata 12/12")
    applier.duplicate(tl)
    assert tl.copia == "carreata 12-12 · Acabamento"


def test_duplicate_nome_ocupado_tenta_numerado():
    tl = Timeline([Item(0, 10)], ocupados={"carreata · Acabamento", "carreata · Acabamento 2"})
    applier.duplicate(tl)
    assert tl.copia == "carreata · Acabamento 3"


def test_duplicate_desiste_depois_de_varias_tentativas():
    import pytest

    class Sempre(Timeline):
        def DuplicateTimeline(self, nome):
            self.tentativas.append(nome)
            return None

    tl = Sempre([Item(0, 10)])
    with pytest.raises(RuntimeError):
        applier.duplicate(tl)
    assert len(tl.tentativas) == applier.MAX_TENTATIVAS_NOME


def test_apply_conta_e_usa_reserva(tmp_path):
    a, b, c = Item(0, 48, aceita_fusion=False), Item(48, 96), Item(96, 144, aceita_comp=False)
    tl = Timeline([a, b, c])
    acoes = [Action("transition", 0, "PFX Whip Pan", 10), Action("transition", 1, "PFX Flash Branco", 10),
             Action("effect", 1, "PFX Zoom Punch"), Action("effect", 2, "PFX Tremor")]
    (tmp_path / "PFX Zoom Punch.comp").write_text("x")
    (tmp_path / "PFX Tremor.comp").write_text("x")
    r = applier.apply(tl, acoes, str(tmp_path))
    assert r["transitions"] == 2 and r["fallbacks"] == 1
    assert a.transicoes[0]["category"] == "simple"
    assert r["effects"] == 1 and r["failed"] == ["PFX Tremor (clipe 3)"]
    assert r["by_name"]["PFX Zoom Punch"] == 1


def test_look_aplica_lut_relativo_so_em_video():
    itens = [Item(0, 48), Transicao(40, 56), Item(48, 96)]
    r = applier.apply(Timeline(itens), [Action("look", -1, "PFX Cinema Frio")], "/nada")
    assert r["look"] == "PFX Cinema Frio" and r["failed"] == []
    assert itens[0].lut == "PowerCut/PFX Cinema Frio.cube" == itens[2].lut
    assert not hasattr(itens[1], "lut")
    assert itens[0].comps == []  # -1 nunca vira clipe


def test_look_falha_vai_para_failed():
    itens = [Item(0, 48), Item(48, 96)]
    itens[0].SetLUT = lambda n, p: False

    def boom(n, p):
        raise RuntimeError("x")
    itens[1].SetLUT = boom
    r = applier.apply(Timeline(itens), [Action("look", -1, "PFX Cinema Frio")], "/nada")
    assert r["look"] is None and r["failed"] == ["PFX Cinema Frio (look)"]


def test_look_parcial_aplica_e_nao_marca_falha_total():
    itens = [Item(0, 48), Item(48, 96)]
    itens[0].SetLUT = lambda n, p: False
    r = applier.apply(Timeline(itens), [Action("look", -1, "PFX Cinema Frio")], "/nada")
    assert r["look"] == "PFX Cinema Frio" and r["failed"] == ["PFX Cinema Frio (look)"]


def test_sem_look_chave_presente_e_indice_negativo_ignorado(tmp_path):
    itens = [Item(0, 48)]
    r = applier.apply(Timeline(itens), [Action("effect", -1, "PFX Tremor")], str(tmp_path))
    assert r["look"] is None and r["effects"] == 0 and itens[0].comps == []


def test_look_pula_grade_remota_e_avisa_uma_vez():
    itens = [Item(0, 48), Item(48, 96), Item(96, 120)]
    itens[0].versao = {"versionType": 1}
    itens[1].versao = {"versionType": 1}
    r = applier.apply(Timeline(itens), [Action("look", -1, "PFX Cinema Frio")], "/nada")
    assert not hasattr(itens[0], "lut") and not hasattr(itens[1], "lut")
    assert itens[2].lut == "PowerCut/PFX Cinema Frio.cube"
    assert r["failed"] == ["PFX Cinema Frio (look: grade remota)"]
    assert r["look"] == "PFX Cinema Frio"


def test_look_versao_inesperada_ou_erro_e_inseguro():
    itens = [Item(0, 48), Item(48, 96)]
    itens[0].versao = None

    def boom():
        raise RuntimeError("x")
    itens[1].GetCurrentVersion = boom
    r = applier.apply(Timeline(itens), [Action("look", -1, "PFX Cinema Frio")], "/nada")
    assert not hasattr(itens[0], "lut") and not hasattr(itens[1], "lut")
    assert r["look"] is None and r["failed"] == ["PFX Cinema Frio (look: grade remota)"]
