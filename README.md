# EcoMonitor Backend

API REST para monitoramento ambiental de queimadas e desmatamento. O backend
oferece autenticação JWT, cadastro e gerenciamento de ocorrências, filtros,
estatísticas para dashboard e documentação OpenAPI, servindo o frontend
Streamlit do EcoMonitor.

## Stack

- Python 3.12
- FastAPI + Uvicorn
- SQLite + SQLModel
- PyJWT
- Passlib + Bcrypt
- Requests
- Python-dotenv
- pytest + httpx2 (testes)

## Estrutura

```text
EcoMonitor-Backend/
├── app/
│   ├── main.py
│   ├── docs.py
│   ├── api/v1/
│   │   ├── api.py
│   │   ├── responses.py
│   │   └── endpoints/
│   │       ├── auth.py
│   │       ├── ocorrencias.py
│   │       ├── stats.py
│   │       └── assistente.py
│   ├── core/
│   │   ├── config.py
│   │   └── security.py
│   ├── db/
│   │   └── session.py
│   ├── models/
│   │   ├── user.py
│   │   └── ocorrencia.py
│   ├── schemas/
│   │   ├── common.py
│   │   ├── info.py
│   │   ├── user.py
│   │   ├── ocorrencia.py
│   │   ├── stats.py
│   │   └── assistente.py
│   └── services/
│       ├── auth_service.py
│       ├── ocorrencia_service.py
│       ├── stats_service.py
│       └── assistente_service.py
├── docs/
│   ├── INTEGRACAO_FRONTEND.md
│   └── GUIA_ANALISTA.md
├── scripts/
│   └── seed_exemplos.py
├── tests/
├── data/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Configuração local

Pré-requisitos: Python 3.12 e Git.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Gere a chave JWT e substitua o valor de `SECRET_KEY` no `.env`:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

### Variáveis de ambiente

| Variável | Padrão | Descrição |
|---|---|---|
| `SECRET_KEY` | — | Chave de assinatura JWT (obrigatória) |
| `ALGORITHM` | `HS256` | Algoritmo do JWT |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Validade do token em minutos |
| `DATABASE_URL` | `sqlite:///./data/ecomonitor.db` | Banco SQLite |
| `CORS_ORIGINS` | vazio | Origens permitidas, separadas por vírgula; defina no `.env` para liberar o frontend |
| `ASSISTENTE_HABILITADO` | `true` | Liga/desliga o assistente de IA |
| `OPENROUTER_API_KEY` | vazio | Chave gratuita do OpenRouter (`https://openrouter.ai/keys`); vazia = assistente responde "não configurado" |
| `OPENROUTER_MODEL` | `openrouter/free` | Modelo gratuito usado (ex.: `openrouter/free`, `google/gemma-4-31b-it:free`) |
| `OPENROUTER_TIMEOUT` | `30` | Tempo máximo de espera da resposta, em segundos |
| `OPENROUTER_SITE_URL` | vazio | URL do projeto enviada ao OpenRouter (cabeçalho `HTTP-Referer`) |
| `OPENROUTER_SITE_NAME` | vazio | Nome do projeto enviado ao OpenRouter (cabeçalho `X-Title`) |

O arquivo `.env` não é versionado. O `.env.example` contém apenas valores
demonstrativos.

## Executar a API

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

- API: `http://127.0.0.1:8000`
- RapiDoc: `http://127.0.0.1:8000/docs`
- Swagger UI: `http://127.0.0.1:8000/swagger`
- ReDoc: `http://127.0.0.1:8000/redoc`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`
- Saúde: `http://127.0.0.1:8000/health`

O banco e as tabelas são criados automaticamente em `data/ecomonitor.db`.

### Documentação interativa

A documentação principal fica em `/docs` e usa **RapiDoc**, escolhido por ter
uma leitura mais limpa e direta que o Swagger:

- navegação lateral por grupo de endpoints;
- busca por rota;
- console para testar requisições;
- autenticação persistente entre recarregamentos;
- exemplos de payload e de resposta.

O **Swagger UI** continua disponível em `/swagger`, e o **ReDoc** em `/redoc`.

Para testar rotas protegidas:

1. Cadastre um usuário em `POST /api/v1/auth/register`.
2. Faça login em `POST /api/v1/auth/login` e copie o `access_token`.
3. Na documentação, abra a seção de autenticação e informe apenas o token.
4. As rotas protegidas usam o cabeçalho `Authorization: Bearer <token>`.

A resposta do login inclui `expires_in`, com a validade do token em segundos.
Ao receber `401`, faça login novamente.

## Endpoints

Prefixo: `/api/v1`.

### Autenticação

| Método | Rota | Autenticação | Descrição |
|---|---|---|---|
| POST | `/auth/register` | Não | Cadastrar usuário |
| POST | `/auth/login` | Não | Autenticar e retornar JWT |
| GET | `/auth/me` | Bearer | Usuário autenticado |

Login e cadastro recebem JSON. A resposta do login contém `access_token`,
`token_type` e `expires_in` (validade em segundos). Nas rotas protegidas, envie:

```http
Authorization: Bearer <access_token>
```

### Ocorrências

| Método | Rota | Autenticação | Descrição |
|---|---|---|---|
| GET | `/ocorrencias` | Bearer | Listar com filtros e paginação |
| POST | `/ocorrencias` | Bearer | Cadastrar ocorrência |
| GET | `/ocorrencias/{id}` | Bearer | Consultar por ID |
| PATCH | `/ocorrencias/{id}` | Bearer | Atualizar parcialmente (responsável ou admin) |
| DELETE | `/ocorrencias/{id}` | Bearer | Excluir (responsável ou admin) |

Filtros da listagem:

- `tipo`: `queimada` ou `desmatamento`.
- `municipio`: busca parcial, sem diferenciar maiúsculas.
- `data_inicio` e `data_fim`: datas ISO inclusivas.
- `page`: página, começando em `1` (padrão `1`).
- `page_size`: itens por página, de `1` a `100` (padrão `20`).

A listagem retorna um envelope paginado:

```json
{
  "items": [],
  "total": 0,
  "page": 1,
  "page_size": 20,
  "pages": 0
}
```

Qualquer usuário autenticado pode consultar os registros. O responsável
(`created_by`) ou um administrador pode alterar ou excluir. O responsável é
sempre definido pelo token, nunca pelo corpo da requisição, e não muda quando
um administrador edita o registro: ficam gravados `updated_by`,
`updated_by_nome` e `updated_at` com a última edição. O `PATCH` atualiza apenas
os campos enviados; `PUT` não é aceito.

### Usuários

| Método | Rota | Autenticação | Descrição |
|---|---|---|---|
| GET | `/usuarios` | Bearer (admin) | Listar contas com perfil |
| PATCH | `/usuarios/{id}/perfil` | Bearer (admin) | Tornar admin ou funcionário |

Rotas exclusivas para administradores. O cadastro público sempre cria
`funcionario`; o campo `perfil` enviado no cadastro é ignorado. O admin não
altera o próprio perfil e o sistema nunca fica sem ao menos um administrador.

### Estatísticas

| Método | Rota | Autenticação | Descrição |
|---|---|---|---|
| GET | `/stats` | Bearer | Indicadores do dashboard |

Retorna total de ocorrências, queimadas, desmatamentos e distribuição por
município e por tipo, calculados no SQLite.

### Assistente de IA

| Método | Rota | Autenticação | Descrição |
|---|---|---|---|
| POST | `/assistente` | Bearer | Perguntar ao assistente (OpenRouter) |

Corpo:

```json
{
  "mensagem": "Como cadastro uma queimada?",
  "historico": [
    { "role": "user", "content": "O que é o EcoMonitor?" },
    { "role": "assistant", "content": "Um sistema de monitoramento." }
  ]
}
```

Resposta:

```json
{
  "resposta": "Para cadastrar uma queimada, vá ao menu \"Nova ocorrência\"...",
  "modelo": "openrouter/free"
}
```

Regras e comportamento:

- `mensagem`: obrigatória, com até 1.000 caracteres (espaços nas bordas são
  ignorados); `historico`: no máximo as 6 últimas mensagens, com `role`
  `user` ou `assistant`.
- O backend monta o contexto com `docs/GUIA_ANALISTA.md` e as estatísticas
  do banco; o modelo não vê descrições de ocorrências individuais.
- O assistente somente orienta: não cria, edita nem exclui dados e não
  substitui a avaliação técnica/legal do analista.
- Limites por usuário: 1 pergunta a cada 3 segundos e 40 por dia, além da
  cota gratuita do OpenRouter (20 requisições/minuto e 50/dia sem créditos).
- Erros amigáveis: `429` (limite atingido), `502` (provedor falhou) e
  `503` (desativado, sem chave, chave inválida ou indisponível).

## Documentação para o frontend

O guia completo para integração com o Streamlit está em
[`docs/INTEGRACAO_FRONTEND.md`](docs/INTEGRACAO_FRONTEND.md), com exemplos de
requisições, respostas, erros, filtros e código com `requests`.

## Testes

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Os testes usam um banco SQLite em memória e não alteram o banco local. As
chamadas ao OpenRouter são simuladas (mock). Cobrem autenticação, cadastro e
duplicidade de email, login, tokens inválidos e expirados, CRUD de
ocorrências, paginação, filtros, permissões, validações, estatísticas,
documentação OpenAPI e o assistente de IA (sucesso, validação, autenticação,
limites, chave ausente, desativado, timeout, cota e resposta vazia).

## Dados de demonstração (opcional)

O script `scripts/seed_exemplos.py` cadastra 40 ocorrências fictícias
(20 queimadas e 20 desmatamentos) no banco configurado, distribuídas nos
últimos 12 meses e vinculadas ao usuário de id 2 (Maria). Os registros ficam
marcados com o prefixo `[exemplo]` na descrição para não se confundirem com
dados reais.

```powershell
# Cadastra os 40 exemplos (não duplica se já existirem)
.\.venv\Scripts\python.exe scripts\seed_exemplos.py

# Remove somente os registros marcados com [exemplo]
.\.venv\Scripts\python.exe scripts\seed_exemplos.py --limpar

# Remove os exemplos e cadastra novamente
.\.venv\Scripts\python.exe scripts\seed_exemplos.py --recriar
```

Use `--usuario-id N` para vincular os exemplos a outro usuário. As ocorrências
reais existentes não são alteradas nem removidas.

## Administração de perfis

Todo cadastro novo nasce como `funcionario`. Para promover ou rebaixar uma
conta sem depender da interface (bootstrap ou recuperação):

```powershell
.\.venv\Scripts\python.exe -m app.cli perfil --email maria@example.com --perfil admin
.\.venv\Scripts\python.exe -m app.cli perfil --email maria@example.com --perfil funcionario
```

Com um admin ativo, a mesma alteração pode ser feita pela tela **Usuários** do
frontend, que usa `GET /usuarios` e `PATCH /usuarios/{id}/perfil`.

## Segurança

- Senhas protegidas com Bcrypt; nunca armazenadas em texto puro.
- JWT assinado com `SECRET_KEY` carregada do ambiente.
- Rotas de ocorrências, estatísticas e assistente protegidas por Bearer token.
- Perfis `admin` e `funcionario` validados no backend a cada requisição.
- Edição e exclusão liberadas ao responsável ou a um administrador; gestão de
  perfis exclusiva de administradores.
- Validação de email, senha, UF, datas e coordenadas.
- Chave do OpenRouter fica somente no `.env` do backend; o frontend nunca a vê.
- O assistente não envia descrições de ocorrências nem dados pessoais ao
  provedor; vai apenas a pergunta, histórico curto e estatísticas agregadas.
- CORS restrito às origens configuradas, sem curinga com credenciais.
- `.env`, `.venv` e bancos locais ignorados pelo Git.

## Cloudflare Tunnel

Para disponibilização externa durante a apresentação:

```powershell
winget install --id Cloudflare.cloudflared --exact
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
cloudflared tunnel --url http://127.0.0.1:8000
```

A URL pública gerada deve ser usada como base da API no frontend. Túneis
rápidos são temporários; encerre o processo após a apresentação. Se o comando
`cloudflared` não for reconhecido, reabra o terminal ou use o caminho completo
`C:\Program Files (x86)\cloudflared\cloudflared.exe`. Detalhes em
[`docs/INTEGRACAO_FRONTEND.md`](docs/INTEGRACAO_FRONTEND.md#8-cloudflare-tunnel).

## Git e publicação

O repositório local usa a branch `main` e commits organizados por etapa. A
publicação no GitHub depende de autenticação prévia:

```powershell
gh auth login
gh repo create EcoMonitor-Backend --private --source . --remote origin --push
```

Nenhum repositório remoto é criado automaticamente sem autenticação e
autorização.

## Status

Implementado e testado:

- Estrutura, configuração, SQLite e CORS.
- Documentação em RapiDoc (`/docs`), Swagger UI (`/swagger`) e ReDoc (`/redoc`).
- Modelos `User` e `Ocorrencia` com relacionamento e integridade referencial.
- Cadastro, login JSON, Bcrypt e JWT com `expires_in`.
- CRUD de ocorrências com paginação, filtros e permissões.
- Atualização parcial com `PATCH` e cabeçalho `Location` na criação.
- Estatísticas agregadas no SQLite.
- Guia de integração para o frontend.
- Assistente de dúvidas via OpenRouter (endpoint autenticado, contexto por
  guia + estatísticas, limites por usuário e erros amigáveis).
- `docs/GUIA_ANALISTA.md` como base de conhecimento editável do assistente.

Pendente apenas de ação externa: autenticação no GitHub e publicação do
repositório privado.
