from app.models import PERFIL_ADMIN, User

BASE = "/api/v1/usuarios"
SENHA = "senhaSegura123"


def _autenticar(
    client,
    email: str,
    nome: str = "Usuário Teste",
) -> tuple[dict[str, str], int]:
    registro = client.post(
        "/api/v1/auth/register",
        json={"nome": nome, "email": email, "senha": SENHA},
    )
    assert registro.status_code == 201

    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "senha": SENHA},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    return headers, registro.json()["id"]


def _promover_admin(session, user_id: int) -> None:
    user = session.get(User, user_id)
    assert user is not None
    user.perfil = PERFIL_ADMIN
    session.add(user)
    session.commit()


def test_listagem_exige_autenticacao(client):
    assert client.get(BASE).status_code == 401


def test_funcionario_nao_lista_usuarios(client):
    headers, _ = _autenticar(client, "funcionario@example.com")

    response = client.get(BASE, headers=headers)

    assert response.status_code == 403


def test_funcionario_nao_altera_perfis(client, session):
    headers, _ = _autenticar(client, "funcionario@example.com")
    _, alvo_id = _autenticar(client, "alvo@example.com")

    response = client.patch(
        f"{BASE}/{alvo_id}/perfil",
        json={"perfil": "admin"},
        headers=headers,
    )

    assert response.status_code == 403
    alvo = session.get(User, alvo_id)
    assert alvo is not None
    assert alvo.perfil == "funcionario"


def test_admin_lista_usuarios(client, session):
    headers, admin_id = _autenticar(client, "admin@example.com")
    _promover_admin(session, admin_id)
    _autenticar(client, "funcionario@example.com", nome="Ana")

    response = client.get(BASE, headers=headers)

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    perfis = {item["email"]: item["perfil"] for item in data}
    assert perfis["admin@example.com"] == "admin"
    assert perfis["funcionario@example.com"] == "funcionario"


def test_admin_promove_e_rebaixa_funcionario(client, session):
    headers, admin_id = _autenticar(client, "admin@example.com")
    _promover_admin(session, admin_id)
    alvo_headers, alvo_id = _autenticar(client, "alvo@example.com")

    promocao = client.patch(
        f"{BASE}/{alvo_id}/perfil",
        json={"perfil": "admin"},
        headers=headers,
    )

    assert promocao.status_code == 200
    assert promocao.json()["perfil"] == "admin"

    # O novo perfil vale imediatamente, sem precisar de novo login.
    me = client.get("/api/v1/auth/me", headers=alvo_headers)
    assert me.status_code == 200
    assert me.json()["perfil"] == "admin"
    assert client.get(BASE, headers=alvo_headers).status_code == 200

    rebaixamento = client.patch(
        f"{BASE}/{alvo_id}/perfil",
        json={"perfil": "funcionario"},
        headers=headers,
    )

    assert rebaixamento.status_code == 200
    assert rebaixamento.json()["perfil"] == "funcionario"
    assert client.get(BASE, headers=alvo_headers).status_code == 403


def test_admin_nao_altera_o_proprio_perfil(client, session):
    headers, admin_id = _autenticar(client, "admin@example.com")
    _promover_admin(session, admin_id)

    response = client.patch(
        f"{BASE}/{admin_id}/perfil",
        json={"perfil": "funcionario"},
        headers=headers,
    )

    assert response.status_code == 400
    admin = session.get(User, admin_id)
    assert admin is not None
    assert admin.perfil == "admin"


def test_perfil_invalido_retorna_422(client, session):
    headers, admin_id = _autenticar(client, "admin@example.com")
    _promover_admin(session, admin_id)
    _, alvo_id = _autenticar(client, "alvo@example.com")

    response = client.patch(
        f"{BASE}/{alvo_id}/perfil",
        json={"perfil": "superadmin"},
        headers=headers,
    )

    assert response.status_code == 422


def test_usuario_inexistente_retorna_404(client, session):
    headers, admin_id = _autenticar(client, "admin@example.com")
    _promover_admin(session, admin_id)

    response = client.patch(
        f"{BASE}/999999/perfil",
        json={"perfil": "admin"},
        headers=headers,
    )

    assert response.status_code == 404
