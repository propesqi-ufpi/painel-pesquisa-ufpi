import pandas as pd

"""Utilitários para importação de dados,
incluindo normalização de colunas,
conversão segura de tipos e logging de resultados."""

_PLACEHOLDERS = {"--", "ni", "nan", "n/a", "none", ""}


def normalizar_colunas(df: pd.DataFrame) -> pd.DataFrame:
    """Padroniza os nomes das colunas retirando caracteres especiais e underscores."""
    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(r'\s+', '_', regex=True)
        .str.replace(r'[^\w]', '', regex=True)
        .str.replace('\xa0', '', regex=False)
    )
    return df


def safe_str(value) -> str | None:
    """Converte value para string limpa ou None.

    - Retorna None para NaN, None, string vazia e placeholders como '--' e 'NI'
    - Faz strip de espaços em todas as extremidades
    - Converte floats inteiros (2017.0) para string sem casa decimal ('2017')
    """
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(value, float) and value == int(value):
        value = int(value)
    result = str(value).strip()
    if result.lower() in _PLACEHOLDERS:
        return None
    return result


def safe_int(value) -> int | None:
    try:
        if pd.isna(value):
            return None
        return int(float(value))
    except Exception:
        return None


def safe_float(value) -> float | None:
    try:
        if pd.isna(value):
            return None
        return float(value)
    except Exception:
        return None


# ── Contagem do que entrou e do que ficou de fora (DAD-05) ───────────────────

class LinhaDescartada(Exception):
    """A linha não vira registro; `args[0]` diz o motivo."""


class ColunaAusente(Exception):
    """A planilha não tem uma coluna obrigatória: nenhuma linha da aba entra."""


def _valor_lido(row, coluna):
    if coluna not in row.index:
        raise ColunaAusente(coluna)
    return row.get(coluna)


def obrigatorio(row, coluna: str, rotulo: str | None = None) -> str:
    """Texto obrigatório. Vazio, "--" ou "nan" descartam a linha em vez de gravar "nan"."""
    valor = safe_str(_valor_lido(row, coluna))
    if valor is None:
        raise LinhaDescartada(f"{rotulo or coluna.upper()} vazio")
    return valor


def obrigatorio_int(row, coluna: str, rotulo: str | None = None) -> int:
    """Número inteiro obrigatório. Texto ("TOTAL") ou vazio descartam a linha."""
    bruto = _valor_lido(row, coluna)
    valor = safe_int(bruto)
    if valor is None:
        texto = safe_str(bruto)
        detalhe = f"não numérico ({texto!r})" if texto else "vazio"
        raise LinhaDescartada(f"{rotulo or coluna.upper()} {detalhe}")
    return valor


class Relatorio:
    """O que uma aba da planilha rendeu: linhas lidas, gravadas e descartadas (com motivo)."""

    def __init__(self, tabela: str, origem: str):
        self.tabela = tabela
        self.origem = origem
        self.lidas = 0
        self.em_branco = 0
        self.inseridas = 0
        self.descartadas: list[dict] = []
        self.erro: str | None = None

    def descartar(self, linha: int, motivo: str):
        self.descartadas.append({"linha": linha, "motivo": motivo})

    def como_dict(self) -> dict:
        return {
            "tabela": self.tabela, "origem": self.origem, "lidas": self.lidas,
            "em_branco": self.em_branco, "inseridas": self.inseridas,
            "descartadas": self.descartadas, "erro": self.erro,
        }

    def imprimir(self):
        print(f"[{self.tabela}] {self.inseridas} de {self.lidas} linha(s) gravadas ({self.origem}).")
        if self.erro:
            print(f"  -> ERRO: {self.erro}")
        if self.descartadas:
            print(f"  -> {len(self.descartadas)} linha(s) descartadas:")
            for d in self.descartadas[:5]:
                print(f"     linha {d['linha']}: {d['motivo']}")
            if len(self.descartadas) > 5:
                print(f"     ... e mais {len(self.descartadas) - 5}.")


def ler_aba(caminho_xlsx: str, aba, rel: Relatorio) -> pd.DataFrame | None:
    """Lê e normaliza a aba; se não der, anota o erro no relatório e devolve None."""
    try:
        return normalizar_colunas(pd.read_excel(caminho_xlsx, sheet_name=aba))
    except Exception as e:
        rel.erro = f"não foi possível ler a aba {aba!r}: {e}"
        return None


def processar(df: pd.DataFrame | None, rel: Relatorio, db, construir) -> Relatorio:
    """
    Transforma cada linha em registro com `construir(row)` e conta o resultado.
    Linhas totalmente vazias não contam como lidas. A linha informada é a do
    Excel (cabeçalho na 1, dados a partir da 2).
    """
    if df is not None:
        for idx, row in df.iterrows():
            if row.isna().all():
                rel.em_branco += 1
                continue
            rel.lidas += 1
            linha = idx + 2
            try:
                db.add(construir(row))
                rel.inseridas += 1
            except LinhaDescartada as e:
                rel.descartar(linha, e.args[0])
            except ColunaAusente as e:
                colunas = ", ".join(map(str, df.columns))
                rel.erro = f"coluna obrigatória {e.args[0]!r} não encontrada (colunas lidas: {colunas})"
                rel.lidas = rel.inseridas = 0
                rel.descartadas = []
                db.rollback()
                break
            except Exception as e:
                rel.descartar(linha, f"erro ao converter: {e}")
        db.commit()
    rel.imprimir()
    return rel
