"""
Pessoas dentro de campos de texto livre (coordenadores, inventores).

As planilhas guardam várias pessoas numa célula só, com separadores e grafias
diferentes: "A; B", "A (COORDENADOR) e B (COORDENADOR ADJUNTO)",
"Prof. Dr. Fulano", "FULANO DE TAL" e "Fulano de Tal". Aqui elas são separadas
e comparadas por uma chave sem acento, caixa ou título, para contar e filtrar
por pessoa. A tabela não muda: tudo é feito na consulta.

Regras de separação (as mesmas da exibição no frontend, mais duas):
  - ";" e "/" sempre separam;
  - " - " (hífen com espaços) separa; "Meio-Norte" não;
  - "," e " e " separam quando vêm depois de um parêntese ("Fulano (USP), Beltrano")
    ou antes de um título ("Fulano e Prof. Beltrano");
  - " E " maiúsculo nunca separa: é parte do nome ("Fernando Lopes E Silva").
  - " e " minúsculo entre nomes em maiúsculas separa
    ("JULIANO VARGAS e ROMINA JULIETA ..."), mas "CARVALHO e MARTINS", com uma
    palavra só depois, continua uma pessoa;
  - " e " minúsculo em nomes de caixa mista separa quando os dois lados têm duas
    ou mais palavras e o lado direito não começa por um sobrenome comum depois
    de "e" ("Robertônio Santos Pessoa e Francisco Meton ..." separa; "Angela
    Martins Braz e Silva" e "Maria e Silva Costa" não). Esses palpites saem em
    `casos_ambiguos` para conferência (DAD-05).
"""
import re
import unicodedata
from collections import Counter, defaultdict

_TITULO = r"(?:prof(?:essora?|a|ª|\.ª)?|dr(?:a|ª)?|doutora?|m\.?\s?sc|m[ea]\.|mestr[ea]|esp\.|especialista|ph\.?\s?d)"
_RE_TITULOS_INICIO = re.compile(rf"^(?:{_TITULO}\.?\s+)+", re.I)
_RE_TITULO_FIM = re.compile(r",?\s+(?:dr(?:a|ª)?|ph\.?\s?d|m\.?\s?sc)\.?$", re.I)
_RE_SEPARA = re.compile(rf"\s*[;/]\s*|\s+-\s+|(?:\s+e|\s*,)\s+(?={_TITULO}\.?\s+\w)", re.I)
_RE_PARENTESE_E_SEGUE = re.compile(r"\)\s*(?:,|\s+e\s+)", re.I)
_RE_PARENTESE = re.compile(r"\([^)]*\)")
_RE_E = re.compile(r"\s+e\s+")  # só o "e" minúsculo
# Sobrenomes que costumam vir depois de "e" dentro de um nome ("Braz e Silva").
_SOBRENOMES_COM_E = {"silva", "souza", "sousa", "lima", "melo", "mello", "castro", "costa",
                     "almeida", "martins", "medeiros", "oliveira", "sa", "santos", "freitas"}

_VAZIOS = {"", "-", "--", "---", "#n/d", "#n/a", "n/a", "nan", "none", "null"}
_PARTICULAS = {"da", "de", "do", "das", "dos", "e", "di", "du", "del", "van", "von"}
_ROMANOS = {"ii", "iii", "iv"}


def chave_pessoa(nome: str) -> str:
    """Chave de comparação: sem acento, sem pontuação, minúsculas, espaços simples."""
    s = unicodedata.normalize("NFKD", nome)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[.'’]", "", s.casefold())
    return " ".join(s.split())


def _sem_titulos(nome: str) -> str:
    nome = _RE_TITULOS_INICIO.sub("", f"{nome} ").strip()
    return _RE_TITULO_FIM.sub("", nome).strip(" ,.")


def _palavras(nome: str) -> list[str]:
    return [p for p in nome.split() if p.casefold() not in _PARTICULAS]


def _em_maiusculas(texto: str) -> bool:
    return all(p == p.upper() for p in _palavras(texto))


def _dividir_no_e(trecho: str) -> tuple[list[str], bool]:
    """Divide em " e " minúsculo quando os dois lados parecem nomes completos.
    Devolve as partes e se a divisão foi um palpite (caixa mista)."""
    partes = _RE_E.split(trecho)
    if len(partes) < 2:
        return [trecho], False
    maiusculas = _em_maiusculas(" ".join(partes))
    pessoas, atual, palpite = [], partes[0], False
    for prox in partes[1:]:
        separa = len(_palavras(atual)) >= 2 and len(_palavras(prox)) >= 2
        if separa and not maiusculas:
            separa = chave_pessoa(prox.split()[0]) not in _SOBRENOMES_COM_E
            palpite = palpite or separa
        if separa:
            pessoas.append(atual)
            atual = prox
        else:
            atual = f"{atual} e {prox}"
    pessoas.append(atual)
    return pessoas, palpite


def _trechos(texto: str) -> list[tuple[str, bool]]:
    """(nome limpo, veio de um ' e ' ambíguo) para cada pessoa do campo."""
    if texto is None:
        return []
    texto = str(texto).strip()
    if texto.casefold() in _VAZIOS:
        return []
    texto = _RE_PARENTESE_E_SEGUE.sub(");", texto)
    texto = _RE_PARENTESE.sub(" ", texto)
    saida = []
    for trecho in _RE_SEPARA.split(texto):
        trecho = " ".join(trecho.split())
        if not trecho:
            continue
        divididos, palpite = _dividir_no_e(trecho)
        for nome in divididos:
            nome = _sem_titulos(nome)
            if nome and nome.casefold() not in _VAZIOS and re.search(r"\w", nome):
                saida.append((nome, palpite))
    return saida


def separar_pessoas(texto) -> list[str]:
    """Nomes das pessoas de um campo, sem títulos nem parênteses, na ordem em que aparecem."""
    return [nome for nome, _ in _trechos(texto)]


def chaves_do_campo(texto) -> set[str]:
    return {chave_pessoa(n) for n in separar_pessoas(texto)}


def casos_ambiguos(valores) -> list[str]:
    """Campos em que um ' e ' foi lido como separador entre duas pessoas."""
    return sorted({v for v in valores if any(amb for _, amb in _trechos(v))})


def _caixa_nome(nome: str) -> str:
    """Nome todo em maiúsculas vira caixa de nome em pt-BR; os demais ficam como estão."""
    if not _em_maiusculas(nome):
        return nome
    palavras = nome.lower().split()
    return " ".join(
        p if i and p in _PARTICULAS else p.upper() if i and p in _ROMANOS else
        re.sub(r"(^|[-'’])(\w)", lambda m: m.group(1) + m.group(2).upper(), p)
        for i, p in enumerate(palavras)
    )


def _melhor_grafia(grafias: Counter) -> str:
    """Prefere a grafia com minúsculas, mais acentos e partículas em minúscula; depois a mais comum."""
    def nota(g):
        return (
            not _em_maiusculas(g),
            sum(1 for c in g if ord(c) > 127),
            sum(1 for p in g.split() if p in _PARTICULAS),
            grafias[g],
        )
    return _caixa_nome(max(grafias, key=nota))


def contar_pessoas(valores) -> list[tuple[str, int]]:
    """
    Quantos registros cada pessoa aparece, a partir dos valores crus do campo
    (um por registro). Uma pessoa repetida no mesmo registro conta uma vez.
    Ordem: total decrescente, depois nome.
    """
    totais: Counter = Counter()
    grafias: dict[str, Counter] = defaultdict(Counter)
    for valor in valores:
        vistos = set()
        for nome in separar_pessoas(valor):
            k = chave_pessoa(nome)
            grafias[k][nome] += 1
            if k not in vistos:
                totais[k] += 1
                vistos.add(k)
    linhas = [(_melhor_grafia(grafias[k]), t) for k, t in totais.items()]
    return sorted(linhas, key=lambda x: (-x[1], chave_pessoa(x[0])))
