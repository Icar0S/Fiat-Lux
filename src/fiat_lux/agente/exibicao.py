"""O que a mensagem exibe de cada passagem e do Evangelho do dia (plano §13.3 e §13.4, ADR-013).

Com o projeto público, a mensagem não reproduz o texto da Matos Soares (domínio público previsto
para 01/01/2028) nem o do lecionário, que é da CNBB:

- a passagem da MS sai na BLIVRE, pelas referências canônicas (o esquema eng é o da BLIVRE). A que
  não tem correspondente na BLIVRE (os deuterocanônicos e os acréscimos gregos de Ester e Daniel)
  fica só com a referência e não pode ser a principal;
- o Evangelho do dia sai na BLIVRE, com o link das leituras na íntegra.

O texto que não é exibido ainda vai ao LLM, para ele entender a passagem, mas não vale como fonte
de citação na V3 (`redacao.permitidas`): o que a mensagem cita é o que ela pode exibir.
"""

from __future__ import annotations

import dataclasses
import re

from fiat_lux.agente.contexto import ContextoDoDia, PoliticaExibicao
from fiat_lux.biblia.referencias import tentar_parse
from fiat_lux.biblia.repositorio import Repositorio, Versiculo
from fiat_lux.config import Settings
from fiat_lux.rag.busca import Candidato

LIVRE = "blivre"
SEM_LICENCA_PUBLICA = frozenset({"ms"})  # traduções que só se exibem com `exibir_ms`
_SOBRESCRITO = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
_NUMERACAO = re.compile(r"\*\*\d+\*\*|[⁰¹²³⁴⁵⁶⁷⁸⁹]+")


def politica(s: Settings) -> PoliticaExibicao:
    lic = s.licencas
    return PoliticaExibicao(lic.exibir_ms, lic.exibir_texto_liturgia, lic.link_leituras or None)


def exibe(traducao: str, pol: PoliticaExibicao) -> bool:
    return pol.exibir_ms or traducao not in SEM_LICENCA_PUBLICA


def _na_livre(c: Candidato, repo: Repositorio) -> list[Versiculo] | None:
    """Os versículos da BLIVRE com o mesmo texto de `c`, em ordem; None se falta algum."""
    achados: dict[int, Versiculo] = {}
    for vid in c.versiculo_ids:
        v = repo.por_id(vid)
        refs = repo.refs_eng(v) if v is not None else []
        if not refs:
            return None
        for ref in refs:
            livro, cap, vers = ref.split(".")
            b = repo.versiculo(LIVRE, livro, int(cap), int(vers))
            if b is None:
                return None
            achados[b.id] = b
    return sorted(achados.values(), key=lambda b: (b.capitulo, b.versiculo)) or None


def converter(c: Candidato, repo: Repositorio) -> Candidato:
    """`c` na BLIVRE, com as mesmas referências canônicas; sem correspondente na BLIVRE para
    todos os versículos, o próprio `c`, marcado para exibir só a referência."""
    versos = _na_livre(c, repo)
    if versos is None:
        return dataclasses.replace(c, exibir_texto=False)
    return dataclasses.replace(
        c,
        traducao=LIVRE,
        livro=versos[0].livro,
        versiculo_ids=[v.id for v in versos],
        refs_canonicas=[v.ref_canonica or v.ref for v in versos],
        texto=" ".join(v.texto for v in versos),
        textos=[v.texto for v in versos],
        caps_vers=[(v.capitulo, v.versiculo) for v in versos],
        exibir_texto=True,
    )


def adaptar(cands: list[Candidato], repo: Repositorio, pol: PoliticaExibicao) -> list[Candidato]:
    """Os candidatos como a mensagem pode exibi-los: na BLIVRE, ou só com a referência."""
    return [c if exibe(c.traducao, pol) else converter(c, repo) for c in cands]


def evangelho_livre(referencia: str, repo: Repositorio) -> str | None:
    """O Evangelho do dia na BLIVRE, com o número de cada versículo sobrescrito (e o do capítulo,
    em negrito, quando a leitura passa de um capítulo a outro). None se a referência não é
    reconhecida ou se falta versículo. Os Evangelhos têm a mesma numeração na CNBB e na BLIVRE."""
    ref = tentar_parse(referencia, "cnbb-lit")
    if ref is None:
        return None
    p = repo.get_passagem(ref, LIVRE)
    if not p.versiculos or p.tem_lacuna:
        return None
    partes: list[str] = []
    cap_anterior = p.versiculos[0][0]
    for cap, vers, texto in p.versiculos:
        numero = str(vers).translate(_SOBRESCRITO)
        if cap != cap_anterior:
            numero, cap_anterior = f"**{cap}** {numero}", cap
        partes.append(f"{numero}{texto}")
    return " ".join(partes)


def sem_numeracao(texto: str) -> str:
    """O texto sem os números de versículo e de capítulo (para comparar citações na V3)."""
    return " ".join(_NUMERACAO.sub(" ", texto).split())


def preparar(ctx: ContextoDoDia, pol: PoliticaExibicao, repo: Repositorio | None) -> None:
    """Aplica a política ao contexto do dia: sem o texto do lecionário, o Evangelho na BLIVRE."""
    ctx.exibicao = pol
    ctx.evangelho_exibido = None
    if ctx.evangelho_ref and not pol.exibir_texto_liturgia and repo is not None:
        ctx.evangelho_exibido = evangelho_livre(ctx.evangelho_ref, repo)
