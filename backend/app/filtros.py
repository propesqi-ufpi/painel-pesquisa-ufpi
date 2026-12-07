"""Filtros reutilizados pelos routers."""
from sqlalchemy import func


def em_lista(coluna, valores):
    """Filtro de seleção múltipla por igualdade exata.

    Ignora maiúsculas/minúsculas e espaços nas pontas, mas não casa trechos:
    selecionar "CT" não traz "CTT" e "ativo" não traz "inativo".
    Os valores vêm das opções de /filtros, que são os próprios valores da coluna.
    """
    normalizados = [v.strip().lower() for v in valores if v is not None]
    return func.lower(func.trim(coluna)).in_(normalizados)


def juntar_variantes(linhas, vazio=None):
    """Junta categorias que só diferem em caixa ou espaços nas pontas.

    Recebe pares (rótulo, valor) de um GROUP BY e devolve pares somados, em
    ordem decrescente de valor: "CT" e " ct " viram uma barra só no gráfico,
    como o filtro (em_lista) já trata os dois como iguais. O rótulo do grupo é
    a grafia com mais registros; no empate, a primeira em ordem alfabética.
    Rótulo vazio vira `vazio` quando informado. O dado no banco não muda.
    """
    grupos = {}
    for rotulo, valor in linhas:
        texto = (rotulo or "").strip()
        if not texto and vazio is not None:
            texto = vazio
        chave = texto.lower()
        grupo = grupos.setdefault(chave, {"total": 0, "grafias": {}})
        grupo["total"] += valor or 0
        grupo["grafias"][texto] = grupo["grafias"].get(texto, 0) + (valor or 0)
    resultado = []
    for grupo in grupos.values():
        rotulo = sorted(grupo["grafias"].items(), key=lambda g: (-g[1], g[0]))[0][0]
        resultado.append((rotulo, grupo["total"]))
    return sorted(resultado, key=lambda r: (-r[1], r[0]))
