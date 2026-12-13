from datetime import datetime

from sqlalchemy import Boolean, JSON, Column, ForeignKey, Integer, String, Text, Date, DateTime, Float, JSON
from app.database import Base

class ProjetoPDI(Base):
    """Alinhado com PROJETOS_PDI.xlsx — aba BancoDeProjetosPesquisaCPESI"""
    __tablename__ = "projetos_pdi"

    id = Column(Integer, primary_key=True, index=True)
    registro = Column(String, nullable=True)         # ex: 'CPCE-020-2015'
    titulo = Column(String, nullable=False)           # Coluna 'PROJETOS'
    coordenador = Column(String, nullable=True)       # Coluna 'COORDENADORES'
    natureza = Column(String, nullable=True)          # ex: 'Pesquisa científica'
    area = Column(String, nullable=True)              # Coluna 'ÁREA DO CONHECIMENTO'
    centro = Column(String, nullable=True)            # ex: 'CCA', 'CCHL'
    modalidade = Column(String, nullable=True)        # ex: 'Projeto interno'
    agencia_fomento = Column(String, nullable=True)   # Coluna 'AGÊNCIA DE FOMENTO'
    valor_total = Column(Float, nullable=True)
    ano_inicio = Column(Integer, nullable=True)       # Coluna 'ANO-I'
    ano_fim = Column(Integer, nullable=True)          # Coluna 'ANO-F'
    situacao = Column(String, nullable=True)          # ex: 'Em andamento', 'Concluído'


class ProjetoFinep(Base):
    """Alinhado com a planilha Projetos_FINEP.xlsx"""
    __tablename__ = "projetos_finep"

    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String, nullable=False)
    edital = Column(String, nullable=True)
    linha_area = Column(String, nullable=True)
    valor = Column(Float, nullable=True)
    status = Column(String, nullable=True)
    coordenador = Column(String, nullable=True)


class VitrineProducao(Base):
    """Reflete os dados analíticos reais da aba 'VITRINE DO MEC'"""
    __tablename__ = "propriedades_intelectuais_detalhado"

    id = Column(Integer, primary_key=True, index=True)
    pedido = Column(String, nullable=True)
    deposito = Column(Date, nullable=True)
    concessao = Column(Date, nullable=True)
    titulo = Column(String, nullable=False)
    descricao = Column(Text, nullable=True)
    diferencial_tecnologico = Column(Text, nullable=True)
    inventores = Column(Text, nullable=True)
    tipo = Column(String, nullable=False)  # SOFTWARE, PATENTE, MARCA, etc.
    ano = Column(Integer, nullable=True)


class ProducaoAnual(Base):
    """Reflete os históricos de contagens das abas de produção anual"""
    __tablename__ = "metricas_producao_anual"

    id = Column(Integer, primary_key=True, index=True)
    ano = Column(Integer, nullable=False)
    tipo = Column(String, nullable=False)  # PATENTE, SOFTWARE, MARCA, etc.
    depositadas = Column(Integer, default=0, nullable=False)
    concedidas = Column(Integer, default=0, nullable=False)
    pendencias = Column(Integer, default=0, nullable=False)
    co_titularidade = Column(Integer, default=0, nullable=False)
    arquivadas = Column(Integer, default=0, nullable=False)
    anuladas = Column(Integer, default=0, nullable=False)
    andamento_ufpi = Column(Integer, default=0, nullable=False)


class Bolsista(Base):
    """Alinhado com a planilha Bolsistas_Produtividade.xlsx"""
    __tablename__ = "bolsistas"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String, nullable=False)
    nivel = Column(String, nullable=True)
    modalidade = Column(String, nullable=True)
    campus_centro = Column(String, nullable=True)
    orgao = Column(String, nullable=True)


class NucleoPesquisa(Base):
    __tablename__ = "nucleos_pesquisa"

    id = Column(Integer, primary_key=True, index=True)  # Campo 'N.'
    denominacao = Column(Text, nullable=False)
    situacao = Column(String, nullable=True)             # Campo 'SITUAÇÃO'
    centro_campus = Column(String, nullable=True)        # Campo 'CENTRO/CAMPUS/PRÓ-REITORIA'
    vinculacao = Column(Text, nullable=True)
    ano_resolucao = Column(Integer, nullable=True)
    coordenador = Column(String, nullable=True)


class GrupoPesquisa(Base):
    __tablename__ = "grupos_pesquisa"

    id = Column(Integer, primary_key=True, index=True)
    nome_grupo = Column(Text, nullable=False)
    nome_lider = Column(String, nullable=True)
    instituicao = Column(String, nullable=True)
    area_predominante = Column(String, nullable=True)
    ultimo_envio = Column(String, nullable=True)
    status = Column(String, nullable=True)
    link_acesso = Column(Text, nullable=True)


class EmpresaIncubada(Base):
    __tablename__ = "empresas_incubadas"

    id = Column(Integer, primary_key=True, index=True)
    nome_projeto = Column(Text, nullable=False)
    tipo_produto_servico = Column(Text, nullable=True)
    objetivo = Column(Text, nullable=True)
    equipe_projeto = Column(Text, nullable=True)
    departamento_coordenador = Column(Text, nullable=True)
    cidade_estado = Column(String, nullable=True)
    periodo_inicio = Column(String, nullable=True)
    periodo_final = Column(String, nullable=True)
    tipo_empresa = Column(String, nullable=True)
    contato = Column(Text, nullable=True)
    investimento = Column(String, nullable=True)
    incubadora = Column(String, nullable=True)
    graduada = Column(String, nullable=True)


class PosGraduacao(Base):
    __tablename__ = "pos_graduacao"

    id = Column(Integer, primary_key=True, index=True) # Mapeia o 'ITEM'
    codigo_curso = Column(String, nullable=True)
    programa = Column(Text, nullable=False)
    nome_curso = Column(Text, nullable=True)
    fone = Column(String, nullable=True)
    email = Column(String, nullable=True)
    centro = Column(String, nullable=True)
    tipo = Column(String, nullable=True)
    modalidade = Column(String, nullable=True)
    nivel = Column(String, nullable=True)
    conceito_capes = Column(Integer, nullable=True)


class Laboratorio(Base):
    __tablename__ = "laboratorios"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(Text, nullable=False)
    sigla = Column(String, nullable=True)
    centro_campi = Column(String, nullable=True)
    endereco = Column(Text, nullable=True)
    responsavel = Column(String, nullable=True)
    email = Column(String, nullable=True)
    site = Column(Text, nullable=True)


class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, nullable=False, index=True)
    senha_hash = Column(String, nullable=False)

class Carga(Base):
    """Uma importação das planilhas: quando foi feita, por quem e quais arquivos entraram."""
    __tablename__ = "cargas"

    id = Column(Integer, primary_key=True, index=True)
    realizada_em = Column(DateTime, nullable=False, index=True)  # UTC, sem fuso
    autor = Column(String, nullable=True)
    arquivos = Column(Text, nullable=True)  # nomes separados por vírgula
    relatorio = Column(JSON, nullable=True)  # qualidade da carga (DAD-05), ver app/qualidade.py


class ChatDocumento(Base):
    """Documento da biblioteca do chatbot. O arquivo fica no armazenamento."""
    __tablename__ = "chat_documentos"

    id = Column(Integer, primary_key=True)
    titulo = Column(String(300), nullable=False)
    tipo = Column(String(20), nullable=False)          # edital | aditivo | resolucao | outro
    programa = Column(String(20), nullable=True)       # pibic | pibiti | pibic-em | None
    data_publicacao = Column(Date, nullable=True)
    url_oficial = Column(Text, nullable=True)
    ativo = Column(Boolean, nullable=False, default=True)
    chave = Column(String(300), nullable=False, unique=True)   # nome no armazenamento
    sha256 = Column(String(64), nullable=False)
    tamanho = Column(Integer, nullable=False)
    # Texto de OCR ou corrigido à mão, com \f entre páginas. Vazio: usa o do PDF.
    texto_revisado = Column(Text, nullable=True)
    estado = Column(String(12), nullable=False, default="pendente")  # indexado | sem_texto | erro
    atualizado_por = Column(String(80), nullable=True)
    atualizado_em = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)


class DocTrecho(Base):
    """Trecho pesquisável. A coluna `busca` (tsvector) existe só no PostgreSQL."""
    __tablename__ = "doc_trechos"

    id = Column(Integer, primary_key=True)
    documento_id = Column(Integer, ForeignKey("chat_documentos.id", ondelete="CASCADE"), nullable=False, index=True)
    documento = Column(String(300), nullable=False)    # título, entra na busca
    pagina = Column(Integer, nullable=False)
    secao = Column(String(300), nullable=True)
    texto = Column(Text, nullable=False)


class ChatSessao(Base):
    """Conversa anônima: o UUID fica no navegador de quem perguntou. Sem IP nem identificação."""
    __tablename__ = "chat_sessoes"

    id = Column(String(36), primary_key=True)
    titulo = Column(String(80), nullable=True)
    criada_em = Column(DateTime, nullable=False, default=datetime.utcnow)
    atualizada_em = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)


class ChatMensagem(Base):
    __tablename__ = "chat_mensagens"

    id = Column(Integer, primary_key=True)
    sessao_id = Column(String(36), ForeignKey("chat_sessoes.id", ondelete="CASCADE"), nullable=False, index=True)
    papel = Column(String(10), nullable=False)          # usuario | assistente
    texto = Column(Text, nullable=False)
    consulta = Column(Text, nullable=True)              # o que foi de fato buscado
    fontes = Column(JSON, nullable=True)
    encaminhada = Column(Boolean, nullable=False, default=False)
    avaliacao = Column(Integer, nullable=True)          # 1 | -1
    tokens_entrada = Column(Integer, nullable=True)
    tokens_saida = Column(Integer, nullable=True)
    criada_em = Column(DateTime, nullable=False, default=datetime.utcnow)


class ChatConfiguracao(Base):
    """Versões do liga e desliga do assistente; vale a mais recente."""
    __tablename__ = "chat_configuracao"

    id = Column(Integer, primary_key=True)
    ligado = Column(Boolean, nullable=False, default=False)
    mensagem = Column(Text, nullable=False)                 # exibida quando indisponível
    teto_diario = Column(Integer, nullable=False, default=0)  # 0: sem teto
    atualizado_por = Column(String(80), nullable=True)
    atualizado_em = Column(DateTime, nullable=False, default=datetime.utcnow)


class ChatUso(Base):
    """Perguntas por dia. À parte das conversas: apagar uma não devolve o teto."""
    __tablename__ = "chat_uso"

    dia = Column(Date, primary_key=True)
    perguntas = Column(Integer, nullable=False, default=0)


class ChatOrientacao(Base):
    """Versões do texto de orientação do assistente; vale a mais recente."""
    __tablename__ = "chat_orientacoes"

    id = Column(Integer, primary_key=True)
    instrucoes = Column(Text, nullable=False, default="")    # formato e tom
    informacoes = Column(Text, nullable=False, default="")   # fatos provisórios, pesquisáveis
    atualizado_por = Column(String(80), nullable=True)
    atualizado_em = Column(DateTime, nullable=False, default=datetime.utcnow)
