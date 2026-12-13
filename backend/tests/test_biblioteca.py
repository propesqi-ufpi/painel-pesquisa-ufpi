import pytest

from app.auth import verificar_autenticacao
from app.chatbot.armazenamento import ArmazenamentoLocal, get_armazenamento
from app.main import app

ROTA = "/chatbot/documentos"


def pdf(texto: str) -> bytes:
    """PDF mínimo de uma página, com texto."""
    conteudo = f"BT /F1 12 Tf 72 720 Td ({texto}) Tj ET".encode("latin-1")
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(conteudo), conteudo),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    saida, posicoes = b"%PDF-1.4\n", []
    for i, objeto in enumerate(objetos, start=1):
        posicoes.append(len(saida))
        saida += b"%d 0 obj\n%s\nendobj\n" % (i, objeto)
    xref = len(saida)
    saida += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % p for p in posicoes)
    return saida + b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % xref


@pytest.fixture
def bucket(client, tmp_path):
    armazenamento = ArmazenamentoLocal(tmp_path)
    app.dependency_overrides[get_armazenamento] = lambda: armazenamento
    yield tmp_path
    for doc in client.get(ROTA).json():
        client.delete(f"{ROTA}/{doc['id']}")
    del app.dependency_overrides[get_armazenamento]


def enviar(client, dados, nome="edital.pdf"):
    return client.post(ROTA, files={"arquivo": (nome, dados, "application/pdf")},
                       data={"titulo": "Edital de teste", "tipo": "edital", "programa": "pibic"})


def test_enviar_indexa_e_guarda_o_arquivo(client, bucket):
    r = enviar(client, pdf("Inscricoes ate maio"))
    assert r.status_code == 201
    doc = r.json()
    assert (doc["estado"], doc["trechos"], doc["ativo"]) == ("indexado", 1, False)
    assert (bucket / doc["chave"]).exists()
    assert client.get(f"{ROTA}/{doc['id']}/arquivo").content.startswith(b"%PDF")


def test_recusa_o_que_nao_e_pdf_e_arquivo_repetido(client, bucket):
    assert enviar(client, b"texto").status_code == 422
    assert enviar(client, pdf("a")).status_code == 201
    assert enviar(client, pdf("a")).status_code == 409


def test_nome_repetido_ou_malicioso_nao_sobrescreve(client, bucket):
    (bucket / "edital.pdf").write_bytes(b"ja estava la")
    assert enviar(client, pdf("b")).json()["chave"] == "edital (2).pdf"
    assert enviar(client, pdf("c"), "../../fora.pdf").json()["chave"] == "fora.pdf"
    assert (bucket / "edital.pdf").read_bytes() == b"ja estava la"


def test_desativar_substituir_e_excluir(client, bucket):
    doc = enviar(client, pdf("velho")).json()
    url = f"{ROTA}/{doc['id']}"
    assert client.patch(url, json={"ativo": False}).json()["ativo"] is False
    assert client.patch(url, json={"titulo": None}).status_code == 422
    novo = client.put(f"{url}/arquivo", files={"arquivo": ("novo.pdf", pdf("novo"), "application/pdf")}).json()
    assert novo["chave"] == "novo.pdf" and not (bucket / doc["chave"]).exists()
    assert client.delete(url).status_code == 204
    assert not (bucket / "novo.pdf").exists() and client.get(ROTA).json() == []


def test_so_administrador(client, bucket):
    app.dependency_overrides[verificar_autenticacao] = lambda: {"sub": "visitante"}
    try:
        assert client.get(ROTA).status_code == 403
    finally:
        app.dependency_overrides[verificar_autenticacao] = lambda: {"sub": "admin"}
