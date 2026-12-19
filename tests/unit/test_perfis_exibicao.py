"""ADR-013, fase 1: o que muda em cada perfil e o que a mensagem pode exibir (plano §13.3 e
§13.4): a Matos Soares sai na BLIVRE (deuterocanônico, só com a referência) e o Evangelho do dia
sai na BLIVRE, com o link das leituras na íntegra."""

from __future__ import annotations

import datetime as dt

import pytest

from fiat_lux.agente import exibicao
from fiat_lux.agente.contexto import ContextoDoDia, PoliticaExibicao
from fiat_lux.agente.fallback import ORACAO_FIXA, oracao_fixa, passagem_fixa
from fiat_lux.agente.montagem import citacao_inline, renderizar_diaria
from fiat_lux.agente.redacao import permitidas, redigir
from fiat_lux.agente.selecao import Escolha, deterministica, validar
from fiat_lux.agente.verificacao import EntradaVerificacao, v7_perfil, verificar
from fiat_lux.liturgia.modelos import DiaLiturgico, Leitura
from fiat_lux.llm.cliente import RespostaLLM
from fiat_lux.llm.esquemas import Redacao, Selecao
from fiat_lux.pastoral import neutralidade, perfil
from fiat_lux.rag.busca import Candidato

LINK = "https://www.cnbb.org.br/liturgia-diaria/"
PUBLICA = PoliticaExibicao(link_leituras=LINK)
PRIVADA = PoliticaExibicao(exibir_ms=True, exibir_texto_liturgia=True, link_leituras=LINK)
TEXTO_CNBB = "39Naqueles dias, Maria partiu apressadamente (texto do lecionário)."


def cand(
    i: int, livro: str, traducao: str = "blivre", exibir: bool = True, cap: int = 5, vers: int = 4
) -> Candidato:
    return Candidato(
        id=f"p:{i}",
        traducao=traducao,
        livro=livro,
        versiculo_ids=[i],
        refs_canonicas=[f"{livro}.{cap}.{vers}"],
        texto=f"Texto {i} da Escritura, longo o bastante para uma citação.",
        textos=[f"Texto {i} da Escritura"],
        caps_vers=[(cap, vers)],
        escores={"S": 1.0 - i / 10},
        exibir_texto=exibir,
    )


def da_base(repo, traducao: str, livro: str, cap: int, v1: int, v2: int) -> Candidato:
    versos = [repo.versiculo(traducao, livro, cap, v) for v in range(v1, v2 + 1)]
    versos = [v for v in versos if v is not None]
    return Candidato(
        id=f"t:{livro}.{cap}.{v1}",
        traducao=traducao,
        livro=livro,
        versiculo_ids=[v.id for v in versos],
        refs_canonicas=[v.ref_canonica for v in versos if v.ref_canonica],
        texto=" ".join(v.texto for v in versos),
        textos=[v.texto for v in versos],
        caps_vers=[(v.capitulo, v.versiculo) for v in versos],
    )


def dia_do_advento() -> DiaLiturgico:
    return DiaLiturgico(
        data=dt.date(2026, 12, 21),
        celebracao="São Pedro Canísio, presbítero e doutor da Igreja",
        grau="memoria_facultativa",
        cor="Roxo",
        tempo="advento",
        semana=4,
        ciclo_dominical="A",
        ciclo_ferial="II",
        leituras=[Leitura(tipo="evangelho", referencia="Lc 1,39-45", texto=TEXTO_CNBB)],
    )


def contexto(nome: str, pol: PoliticaExibicao = PUBLICA) -> ContextoDoDia:
    ctx = ContextoDoDia(data=dt.date(2026, 12, 21), liturgia=dia_do_advento(), perfil=perfil(nome))
    ctx.evangelho_ref, ctx.evangelho_texto = "Lc 1,39-45", TEXTO_CNBB
    ctx.exibicao = pol
    return ctx


def redacao(**mudancas: str) -> Redacao:
    base = {
        "olhar_sobre_o_dia": " ".join(["palavra"] * 60),
        "reflexao": "A Palavra diz: {{P1}} Também {{C2}} fala disso. " + " ".join(["x"] * 220),
        "ensinamento": "Deus está perto de quem sofre.",
        "gesto": "Reze hoje por uma pessoa que sofre.",
        "oracao": " ".join(["Senhor"] * 50),
    }
    base.update(mudancas)
    return Redacao(**base)


# ------------------------------------------------------------------ perfis


def test_perfis_trazem_o_que_muda_em_cada_tradicao():
    cat, ev, ecu = perfil("catolico"), perfil("evangelico"), perfil("ecumenico")
    assert cat.linha_liturgica == "completa" and cat.celebracao_na_redacao
    assert not cat.instrucoes and not cat.termos_vetados
    for p in (ev, ecu):
        assert p.linha_liturgica == "tempo" and not p.celebracao_na_redacao and p.instrucoes
    # já na forma de `chave()` e sem repetição ("ave-maria" e "ave maria" são o mesmo termo)
    assert "nossa senhora" in ev.termos_vetados and "ave maria" in ev.termos_vetados
    assert len(set(ev.termos_vetados)) == len(ev.termos_vetados)
    assert "mae de deus" in ev.termos_vetados and "mae de deus" not in ecu.termos_vetados
    assert oracao_fixa(cat) == ORACAO_FIXA
    assert oracao_fixa(ev).endswith("Em nome de Jesus. Amém.")
    assert oracao_fixa(ecu).endswith("Por Jesus Cristo, nosso Senhor. Amém.")


def test_v7_reprova_o_termo_vetado_pelo_perfil():
    ev = perfil("evangelico")
    texto = "Peçamos a Nossa Senhora que interceda por nós."
    assert not v7_perfil("evangelico", [("MAT", False)], True, texto, ev.termos_vetados).ok
    assert v7_perfil("catolico", [("MAT", False)], True, texto, ()).ok
    # palavra inteira, sem acento nem maiúscula: "santo" sozinho não é "santo do dia"
    assert v7_perfil("evangelico", [], True, "Deus é santo, e o dia é dele.", ev.termos_vetados).ok
    r = redacao(oracao="Rogai por nós, Santa Mãe de Deus. " + " ".join(["Senhor"] * 40))
    checagens = verificar(
        EntradaVerificacao(
            redacao=r,
            permitidas=[],
            textos_permitidos=[],
            urls_permitidas=set(),
            sensibilidades=set(),
            perfil="evangelico",
            livros_passagens=[("MAT", False)],
            neutralidade=neutralidade(),
            termos_vetados=ev.termos_vetados,
        )
    )
    v7 = next(c for c in checagens if c.id == "V7")
    assert not v7.ok and "rogai por nos" in v7.motivo and "mae de deus" in v7.motivo


# ------------------------------------------------------------------ Matos Soares → BLIVRE


def test_passagem_da_ms_sai_na_blivre_pela_referencia_canonica(repo):
    ms = da_base(repo, "ms", "PSA", 22, 1, 6)  # Sl 22 na Vulgata = Sl 23 no hebraico
    livre = exibicao.converter(ms, repo)
    assert livre.traducao == "blivre" and livre.exibir_texto
    assert livre.rotulo() == "Sl 23,1-6"
    assert livre.texto == repo.get_passagem("Sl 23,1-6", "blivre").texto
    assert livre.refs_canonicas == ms.refs_canonicas  # a repetição e o estado não mudam
    assert livre.texto != ms.texto


def test_versiculo_fundido_na_ms_traz_os_dois_na_blivre(repo):
    """Na MS, 1Cr 11,46 contém também o v. 47 (fusão): a BLIVRE traz os dois."""
    livre = exibicao.converter(da_base(repo, "ms", "1CH", 11, 45, 46), repo)
    assert livre.caps_vers == [(11, 45), (11, 46), (11, 47)]


def test_deuterocanonico_fica_so_com_a_referencia(repo):
    ms = da_base(repo, "ms", "SIR", 2, 1, 6)
    k = exibicao.converter(ms, repo)
    assert not k.exibir_texto and k.traducao == "ms" and k.texto == ms.texto
    assert citacao_inline(k) == k.rotulo() == "Eclo 2,1-6"
    # com licença (uso pessoal), nada muda
    assert exibicao.adaptar([ms], repo, PRIVADA) == [ms]
    assert exibicao.adaptar([ms], repo, PUBLICA)[0].exibir_texto is False


def test_evangelho_do_dia_na_blivre_numerado(repo):
    ev = exibicao.evangelho_livre("Mt 9,35–10,1.6-8", repo)
    assert ev is not None and ev.startswith("³⁵")
    assert "**10** ¹" in ev and " ⁶" in ev  # muda de capítulo e pula do v. 1 para o 6
    assert exibicao.evangelho_livre("referência que não existe", repo) is None
    assert exibicao.sem_numeracao("³⁵E Jesus **10** ¹E disse") == "E Jesus E disse"


def test_preparar_so_troca_o_evangelho_sem_licenca(repo):
    ctx = contexto("catolico")
    exibicao.preparar(ctx, PUBLICA, repo)
    assert ctx.evangelho_exibido and ctx.evangelho_exibido.startswith("³⁹")
    exibicao.preparar(ctx, PRIVADA, repo)
    assert ctx.evangelho_exibido is None and ctx.exibicao is PRIVADA


# ------------------------------------------------------------------ seleção e redação


def test_principal_precisa_de_texto_exibivel():
    mapa = {"cand_01": cand(1, "SIR", "ms", exibir=False), "cand_02": cand(2, "JHN")}
    mapa["cand_03"] = cand(3, "PSA", cap=23, vers=1)
    s = Selecao(
        principal="cand_01",
        complementares=["cand_02", "cand_03"],
        temas_atendidos=[],
        ligacao_liturgica="",
        justificativa="",
        alertas=[],
    )
    assert any("so_referencia" in e for e in validar(s, mapa, perfil_evangelico=False))
    como_complementar = s.model_copy(
        update={"principal": "cand_02", "complementares": ["cand_01", "cand_03"]}
    )
    assert validar(como_complementar, mapa, perfil_evangelico=False) == []
    d = deterministica(list(mapa.values()), "teste")  # o cand_01 tem o maior escore
    assert d.principal.id == "p:2" and any(c.id == "p:1" for c in d.complementares)


def test_v3_so_aceita_citacao_do_que_a_mensagem_exibe():
    so_ref = cand(2, "SIR", "ms", exibir=False)
    e = Escolha(principal=cand(1, "MAT"), complementares=[so_ref, cand(3, "PSA")])
    ctx = contexto("ecumenico")
    ctx.evangelho_exibido = "³⁹E naqueles dias, Maria levantou-se"
    refs, textos = permitidas(ctx, e)
    assert "Texto 1 da Escritura" in textos and "Texto 2 da Escritura" not in textos
    assert TEXTO_CNBB not in textos and "E naqueles dias, Maria levantou-se" in textos
    assert any(r.livro == "SIR" for r in refs)  # a referência continua citável (V2)
    ctx.exibicao, ctx.evangelho_exibido = PRIVADA, None
    assert TEXTO_CNBB in permitidas(ctx, e)[1]


class _Gravador:
    nome = "gravador"

    def __init__(self) -> None:
        self.pedidos: list = []

    def gerar(self, pedido, esquema):
        self.pedidos.append(pedido)
        return RespostaLLM(dados=redacao(), modelo="x")


@pytest.mark.parametrize(
    ("nome", "com_celebracao"), [("catolico", True), ("evangelico", False), ("ecumenico", False)]
)
def test_redacao_recebe_as_instrucoes_e_a_celebracao_conforme_o_perfil(nome, com_celebracao):
    llm = _Gravador()
    e = Escolha(principal=cand(1, "MAT"), complementares=[cand(2, "JHN"), cand(3, "PSA")])
    redigir(contexto(nome), e, llm, "m")
    pedido = llm.pedidos[0]
    assert ("Pedro Canísio" in pedido.usuario) is com_celebracao
    assert ("Perfil dos leitores:" in pedido.sistema) is (not com_celebracao)


# ------------------------------------------------------------------ montagem


def test_mensagem_evangelica_sem_celebracao_e_com_o_evangelho_na_blivre(repo):
    ctx = contexto("evangelico")
    exibicao.preparar(ctx, PUBLICA, repo)
    e = Escolha(principal=cand(1, "MAT"), complementares=[cand(2, "JHN"), cand(3, "PSA")])
    md = renderizar_diaria(ctx, e, redacao(), "0.1.0")
    linhas = md.splitlines()
    assert "**Advento** · 4ª semana" in linhas
    assert "Pedro Canísio" not in md and "cor roxo" not in md
    assert "## Leitura do lecionário — Lc 1,39-45 (BLIVRE)" in linhas
    assert "texto do lecionário" not in md and "³⁹E naqueles dias" in md
    assert f"[Leituras do dia na íntegra]({LINK})" in linhas
    assert "Matos Soares" not in md and "Bíblia Livre (BLIVRE)" in md
    assert "Referências das leituras: Liturgia Diária" in md


def test_deuterocanonico_do_ecumenico_aparece_so_com_a_referencia(repo):
    ctx = contexto("ecumenico")
    exibicao.preparar(ctx, PUBLICA, repo)
    so_ref = cand(2, "SIR", "ms", exibir=False, cap=2, vers=1)
    e = Escolha(principal=cand(1, "MAT"), complementares=[cand(3, "PSA"), so_ref])
    md = renderizar_diaria(ctx, e, redacao(), "0.1.0")
    item = next(ln for ln in md.splitlines() if ln.startswith("- **Eclo 2,1**"))
    assert "(MS)" not in item and "livro deuterocanônico" in item
    assert item.endswith("*texto não reproduzido aqui; leia na sua Bíblia*")
    assert "Também Eclo 2,1 fala disso." in md  # o {{C2}} vira só a referência
    assert "Texto 2 da Escritura" not in md and "Matos Soares" not in md


def test_mensagem_catolica_com_licenca_mantem_o_formato_completo():
    ctx = contexto("catolico", PRIVADA)
    e = Escolha(
        principal=cand(1, "MAT", "ms"), complementares=[cand(2, "JHN", "ms"), cand(3, "PSA", "ms")]
    )
    md = renderizar_diaria(ctx, e, redacao(), "0.1.0")
    linhas = md.splitlines()
    assert (
        "**São Pedro Canísio, presbítero e doutor da Igreja** · Advento (4ª semana) · cor roxo · "
        "Ano A / II"
    ) in linhas
    assert "## Evangelho do dia — Lc 1,39-45" in linhas and "³⁹Naqueles dias" in md
    assert "na íntegra" not in md
    assert "Texto bíblico: Bíblia Sagrada, trad. Pe. Manuel de Matos Soares (1956) · Leituras" in md


def test_passagem_fixa_da_contingencia_sai_na_blivre_sem_licenca(repo):
    ctx = ContextoDoDia(data=dt.date(2026, 12, 21), liturgia=None, perfil=perfil("catolico"))
    assert passagem_fixa(ctx, repo, None).traducao == "blivre"
    ctx.exibicao = PRIVADA
    assert passagem_fixa(ctx, repo, None).traducao == "ms"
