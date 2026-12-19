"""Montagem final (plano §8.7 e Apêndice A): placeholders → texto da base, template Jinja."""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from fiat_lux.agente.contexto import ContextoDoDia
from fiat_lux.agente.selecao import Escolha
from fiat_lux.biblia.modelos import TRADUCOES
from fiat_lux.llm.esquemas import Redacao
from fiat_lux.noticias.modelos import ESCOPOS, Medicao
from fiat_lux.rag.busca import Candidato

DIR_TEMPLATES = Path(__file__).resolve().parents[1] / "entrega" / "templates"
_ENV = Environment(
    loader=FileSystemLoader(str(DIR_TEMPLATES)),
    undefined=StrictUndefined,
    trim_blocks=False,
    lstrip_blocks=False,
    keep_trailing_newline=True,
    autoescape=False,
)
MESES = (
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
)
DIAS = (
    "segunda-feira",
    "terça-feira",
    "quarta-feira",
    "quinta-feira",
    "sexta-feira",
    "sábado",
    "domingo",
)
TEMPOS = {
    "advento": "Advento",
    "natal": "Tempo do Natal",
    "comum": "Tempo Comum",
    "quaresma": "Quaresma",
    "triduo": "Tríduo Pascal",
    "pascoa": "Tempo Pascal",
}
FAIXAS = {"calmo": "calmo", "atencao": "atenção", "tensao": "tensão", "crise": "crise"}
# a passagem cujo texto a mensagem não pode exibir (ADR-013) sai só com a referência
NOTA_SO_REFERENCIA = "texto não reproduzido aqui; leia na sua Bíblia"


def _compactar(md: str) -> str:
    """No máximo uma linha em branco seguida; termina com uma quebra de linha."""
    return re.sub(r"\n{3,}", "\n\n", md).strip() + "\n"


_SOBRESCRITO = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
_NUM_VERSICULO = re.compile(r"(?<![\w\d])(\d{1,3})(?=[A-Za-zÀ-ÿ“\"‘'(])")


def formatar_leitura(texto: str | None) -> str | None:
    """Números de versículo colados ao texto da API ("13Estava") viram sobrescritos (¹³Estava)."""
    if not texto:
        return texto
    return _NUM_VERSICULO.sub(lambda m: m.group(1).translate(_SOBRESCRITO), texto)


def data_extenso(d: dt.date) -> str:
    return f"{DIAS[d.weekday()]}, {d.day} de {MESES[d.month - 1]} de {d.year}"


def citacao_inline(c: Candidato, max_palavras: int = 22) -> str:
    """Citação curta dentro da reflexão (o texto completo já aparece em destaque); da passagem
    sem texto exibível, só a referência."""
    if not c.exibir_texto:
        return c.rotulo()
    texto = c.texto.strip()
    palavras = texto.split()
    if len(palavras) > max_palavras:
        corte = " ".join(palavras[:max_palavras])
        fim_frase = max(corte.rfind(p) for p in (".", ";", ":", "!", "?"))
        corte = corte[: fim_frase + 1] if fim_frase > len(corte) // 2 else corte.rstrip(",;:") + "…"
        texto = corte
    return f"“{texto}” ({c.rotulo()})"


_FIM_DE_FRASE = re.compile(r"(?:(?<=[.!?…])|(?<=[.!?…][\"”’)]))\s+(?=[A-ZÀ-Ú“\"{])")


def paragrafar(texto: str, frases: int = 3) -> str:
    """A reflexão que veio num bloco só, em parágrafos de `frases` frases (sem deixar uma frase
    sozinha no fim). Vem antes de `substituir`: a citação bíblica tem pontos dentro."""
    t = texto.strip()
    if "\n\n" in t:
        return t
    partes = _FIM_DE_FRASE.split(t)
    if len(partes) < frases + 2:
        return t
    grupos = [partes[i : i + frases] for i in range(0, len(partes), frases)]
    if len(grupos) > 1 and len(grupos[-1]) == 1:
        ultima = grupos.pop()
        grupos[-1] += ultima
    return "\n\n".join(" ".join(g) for g in grupos)


def substituir(texto: str, escolha: Escolha) -> str:
    mapa = {"P1": escolha.principal}
    for i, c in enumerate(escolha.complementares[:2], 1):
        mapa[f"C{i}"] = c
    return re.sub(
        r"\{\{\s*(P1|C1|C2)\s*\}\}",
        lambda m: citacao_inline(mapa[m.group(1)]) if m.group(1) in mapa else "",
        texto,
    )


def passagem_da_mensagem(c: Candidato, rotulo_deutero: str | None) -> dict[str, Any]:
    """A passagem para o template; sem texto exibível, só a referência e a nota."""
    return {
        "ref": c.rotulo(),
        "traducao": TRADUCOES[c.traducao].sigla if c.exibir_texto else None,
        "texto": c.texto if c.exibir_texto else None,
        "rotulo_deutero": rotulo_deutero if (c.deutero and rotulo_deutero) else None,
    }


def atribuicao(traducoes: set[str]) -> str:
    return " · ".join(str(TRADUCOES[t].atribuicao or TRADUCOES[t].nome) for t in sorted(traducoes))


def traducoes_exibidas(passagens: list[Candidato], evangelho: dict[str, Any] | None) -> set[str]:
    """As traduções cujo texto aparece na mensagem (a da passagem só com referência, não)."""
    usadas = {c.traducao for c in passagens if c.exibir_texto}
    if evangelho and evangelho.get("id_traducao"):
        usadas.add(evangelho["id_traducao"])
    return usadas


def link_leituras(ctx: ContextoDoDia) -> str | None:
    """O link das leituras na íntegra, quando a mensagem não exibe o texto do lecionário."""
    pol = ctx.exibicao
    return None if pol.exibir_texto_liturgia else pol.link_leituras


def evangelho_da_mensagem(ctx: ContextoDoDia) -> dict[str, Any] | None:
    """O Evangelho do dia como a mensagem pode exibi-lo (ADR-013): o texto do lecionário só com
    licença; sem ela, o mesmo Evangelho na BLIVRE e o link das leituras na íntegra (sem a
    BLIVRE, só a referência e o link)."""
    if not ctx.evangelho_ref:
        return None
    texto: str | None = None
    id_traducao: str | None = None
    if ctx.exibicao.exibir_texto_liturgia:
        texto = formatar_leitura(ctx.evangelho_texto)
    elif ctx.evangelho_exibido:
        texto, id_traducao = ctx.evangelho_exibido, "blivre"
    return {
        "referencia": ctx.evangelho_ref,
        "texto": texto,
        "traducao": TRADUCOES[id_traducao].sigla if id_traducao else None,
        "id_traducao": id_traducao,
        "link": link_leituras(ctx),
    }


def creditos_leituras(ctx: ContextoDoDia) -> str:
    if ctx.exibicao.exibir_texto_liturgia:
        return "Leituras: Liturgia Diária"
    return "Referências das leituras: Liturgia Diária"


def linha_liturgica(ctx: ContextoDoDia) -> dict[str, Any]:
    """O cabeçalho litúrgico do perfil: completo (celebração, tempo, cor e ciclos) ou só o
    tempo e a semana (perfis evangélico e ecumênico, ADR-013)."""
    lit = ctx.liturgia
    return {
        "completa": ctx.perfil.linha_liturgica != "tempo",
        "celebracao": lit.celebracao if lit else "",
        "tempo": TEMPOS.get(ctx.tempo, ctx.tempo),
        "semana": lit.semana
        if lit and lit.tempo in {"comum", "advento", "quaresma", "pascoa"}
        else None,
        "cor": (lit.cor.lower() if lit else ""),
        "ciclo_dominical": lit.ciclo_dominical if lit else "",
        "ciclo_ferial": lit.ciclo_ferial if lit else "",
    }


def medidor_do_dia(medicoes: dict[str, Medicao]) -> dict[str, dict[str, str] | None] | None:
    """O medidor da mensagem: os três escopos sempre presentes, com None no que não foi medido
    (um RSS que falhou, por exemplo). O template usa StrictUndefined: sem a chave, o
    `{% if medidor.regional %}` quebrava a montagem e a mensagem saía em contingência."""
    escopos: dict[str, dict[str, str] | None] = {
        e: {"indice": f"{m.indice:.0f}", "faixa": FAIXAS[m.faixa]}
        if (m := medicoes.get(e))
        else None
        for e in ESCOPOS
    }
    return escopos if any(escopos.values()) else None


def renderizar_diaria(
    ctx: ContextoDoDia, escolha: Escolha, redacao: Redacao, versao: str, regiao: str = "Ceará"
) -> str:
    passagens = [escolha.principal, *escolha.complementares]
    evangelho = evangelho_da_mensagem(ctx)
    noticias_gdelt = False
    return _compactar(
        _ENV.get_template("diaria.md.j2").render(
            data_extenso=data_extenso(ctx.data),
            liturgia=linha_liturgica(ctx),
            medidor=medidor_do_dia(ctx.medicoes),
            calibrando=ctx.calibrando,
            regiao=regiao,
            olhar_sobre_o_dia=substituir(redacao.olhar_sobre_o_dia, escolha),
            links=[{"dominio": d, "url": u} for d, u in ctx.links[:3]],
            evangelho=evangelho,
            rotulo_evangelho=ctx.perfil.rotulo_evangelho,
            p1=passagem_da_mensagem(escolha.principal, ctx.perfil.rotulo_deutero),
            reflexao=substituir(paragrafar(redacao.reflexao), escolha),
            ensinamento=substituir(redacao.ensinamento, escolha),
            gesto=substituir(redacao.gesto, escolha),
            oracao=substituir(redacao.oracao, escolha),
            complementares=[
                passagem_da_mensagem(c, ctx.perfil.rotulo_deutero)
                for c in escolha.complementares[:2]
            ],
            nota_so_referencia=NOTA_SO_REFERENCIA,
            atribuicao=atribuicao(traducoes_exibidas(passagens, evangelho)),
            creditos_leituras=creditos_leituras(ctx),
            creditos_noticias=(
                "The GDELT Project e fontes indicadas"
                if noticias_gdelt
                else "fontes indicadas (RSS)"
            )
            if ctx.noticias_disponiveis
            else None,
            versao=versao,
        )
    )


def renderizar_fallback(
    ctx: ContextoDoDia, passagem: Candidato | None, motivo: str, oracao: str, versao: str
) -> str:
    evangelho = evangelho_da_mensagem(ctx)
    return _compactar(
        _ENV.get_template("fallback.md.j2").render(
            data_extenso=data_extenso(ctx.data),
            liturgia=linha_liturgica(ctx),
            evangelho=evangelho,
            rotulo_evangelho=ctx.perfil.rotulo_evangelho,
            passagem=passagem_da_mensagem(passagem, ctx.perfil.rotulo_deutero)
            if passagem
            else None,
            nota_so_referencia=NOTA_SO_REFERENCIA,
            atribuicao=atribuicao(traducoes_exibidas([passagem] if passagem else [], evangelho)),
            creditos_leituras=creditos_leituras(ctx),
            oracao=oracao,
            motivo=motivo,
            versao=versao,
        )
    )


def renderizar(template: str, **ctx: Any) -> str:
    """Renderiza um template de `entrega/templates` com o mesmo ambiente da mensagem diária."""
    return _compactar(_ENV.get_template(template).render(**ctx))
