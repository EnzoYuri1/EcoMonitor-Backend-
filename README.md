# EcoMonitor Backend

API REST para monitoramento ambiental de **queimadas** e **desmatamento**, com
foco na Amazônia Legal e no Estado do Pará. O backend centraliza o registro de
ocorrências, a autenticação com perfis de acesso, os indicadores do dashboard,
um assistente de IA para dúvidas operacionais e a **Central de Informações
Ambientais**, que agrega notícias, artigos científicos e dados oficiais do
INPE/NASA. Serve o frontend Streamlit do EcoMonitor.

## Sumário

- [Funcionalidades](#funcionalidades)
- [Stack](#stack)
- [Arquitetura e estrutura](#arquitetura-e-estrutura)
- [Início rápido](#início-rápido)
- [Configuração](#configuração)
- [Executar a API](#executar-a-api)
- [Autenticação e perfis de acesso](#autenticação-e-perfis-de-acesso)
- [Referência de endpoints](#referência-de-endpoints)
- [Central de Informações Ambientais](#central-de-informações-ambientais)
- [Assistente de IA](#assistente-de-ia)
- [Linha de comando (CLI)](#linha-de-comando-cli)
- [Banco de dados e migrações](#banco-de-dados-e-migrações)
- [Testes](#testes)
- [Scripts utilitários](#scripts-utilitários)
- [Segurança](#segurança)
- [Disponibilização externa](#disponibilização-externa)
- [Documentação complementar](#documentação-complementar)

## Funcionalidades

- **Autenticação JWT** com senhas protegidas por Bcrypt.
- **Perfis de acesso** `admin` e `funcionario`, validados no backend a cada
  requisição, com gestão de usuários pela API e pela CLI.
- **Ocorrências ambientais**: CRUD com paginação, filtros, controle de
  autoria e auditoria da última edição.
- **Estatísticas** agregadas para o dashboard.
- **Central de Informações Ambientais**: notícias (RSS e GNews), artigos
  científicos (OpenAlex/Crossref) e monitoramento oficial (INPE Queimadas,
  TerraBrasilis/DETER/PRODES e NASA FIRMS), com cache local e painel de saúde
  das integrações.
- **Assistente de IA** via OpenRouter, restrito a orientar o uso do sistema.
- **Documentação OpenAPI** em RapiDoc, Swagger UI e ReDoc.
- **CLI** para atualização agendada de dados e administração de perfis.

## Stack

| Camada | Tecnologia |
|---|---|
| Linguagem | Python 3.12 |
| Framework | FastAPI + Uvicorn |
| Persistência | SQLite + SQLModel |
| Autenticação | PyJWT, Passlib e Bcrypt |
| Integrações externas | Requests |
| Configuração | python-dotenv |
| Testes | pytest + httpx2 |

As versões fixadas estão em [`requirements.txt`](requirements.txt).

## Arquitetura e estrutura

A aplicação segue uma separação em camadas: **endpoints** (HTTP e validação) →
**services** (regras de negócio) → **models/db** (persistência), com
**integrations** isoladas por fonte externa.

```text
EcoMonitor-Backend/
├── app/
│   ├── main.py                 # Aplicação FastAPI, CORS e rotas de saúde
│   ├── docs.py                 # Páginas RapiDoc/Swagger/ReDoc e metadados OpenAPI
│   ├── cli.py                  # Utilitário de linha de comando
│   ├── api/v1/
│   │   ├── api.py              # Agregador de rotas
│   │   ├── responses.py        # Respostas de erro padronizadas
│   │   └── endpoints/
│   │       ├── auth.py
│   │       ├── ocorrencias.py
│   │       ├── stats.py
│   │       ├── usuarios.py
│   │       ├── assistente.py
│   │       └── central.py
│   ├── core/
│   │   ├── config.py           # Variáveis de ambiente e validações de inicialização
│   │   ├── security.py         # Hash de senha e JWT
│   │   └── ratelimit.py        # Limite de requisições por IP (Central)
│   ├── db/
│   │   ├── session.py          # Engine e criação de tabelas
│   │   └── migrations.py       # Migrações leves e idempotentes (SQLite)
│   ├── integrations/           # Conectores de fontes externas
│   │   ├── base.py             # Cliente HTTP seguro e utilitários
│   │   ├── rss.py
│   │   ├── gnews.py
│   │   ├── openalex.py
│   │   ├── inpe_queimadas.py
│   │   ├── terrabrasilis.py
│   │   └── firms.py
│   ├── models/                 # user, ocorrencia, central
│   ├── schemas/                # Contratos de entrada e saída (Pydantic)
│   └── services/               # auth, ocorrencia, stats, assistente, central
├── config/
│   └── fontes_rss.json         # Feeds RSS configuráveis
├── docs/                       # Documentação técnica e guias
├── scripts/
│   ├── seed_exemplos.py        # Dados de demonstração
│   └── load_test.py            # Teste de carga simples
├── tests/                      # Suíte pytest
├── data/                       # Banco SQLite local (não versionado)
├── .env.example
├── requirements.txt
└── README.md
```

## Início rápido

Pré-requisitos: **Python 3.12** e **Git**.

```powershell
git clone https://github.com/EnzoYuri1/EcoMonitor-Backend-.git
cd EcoMonitor-Backend-

py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"   # cole o valor em SECRET_KEY no .env

python -m uvicorn app.main:app --reload
```

Acesse `http://127.0.0.1:8000/docs`. O banco e as tabelas são criados
automaticamente na primeira execução.

## Configuração

Toda a configuração é feita por variáveis de ambiente, lidas do arquivo `.env`
na raiz (modelo em [`.env.example`](.env.example)). O `.env` não é versionado.

### Núcleo da API

| Variável | Padrão | Descrição |
|---|---|---|
| `SECRET_KEY` | — | Chave de assinatura JWT. **Obrigatória**, mínimo de 32 caracteres e diferente do valor de exemplo |
| `ALGORITHM` | `HS256` | Algoritmo do JWT |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Validade do token, em minutos (deve ser positiva) |
| `DATABASE_URL` | `sqlite:///./data/ecomonitor.db` | Banco SQLite |
| `CORS_ORIGINS` | vazio | Origens permitidas, separadas por vírgula. Curinga `*` não é aceito |

### Assistente de IA

| Variável | Padrão | Descrição |
|---|---|---|
| `ASSISTENTE_HABILITADO` | `true` | Liga ou desliga o assistente |
| `OPENROUTER_API_KEY` | vazio | Chave gratuita em <https://openrouter.ai/keys>. Vazia: o assistente responde que não está configurado |
| `OPENROUTER_MODEL` | `openrouter/free` | Modelo utilizado |
| `OPENROUTER_TIMEOUT` | `30` | Tempo máximo de resposta, em segundos |
| `OPENROUTER_SITE_URL` | vazio | Cabeçalho `HTTP-Referer` enviado ao provedor |
| `OPENROUTER_SITE_NAME` | vazio | Cabeçalho `X-Title` enviado ao provedor |

### Central de Informações Ambientais

| Variável | Padrão | Descrição |
|---|---|---|
| `CENTRAL_CONTACT_EMAIL` | `contato@ecomonitor.local` | Contato institucional enviado no `User-Agent` das coletas |
| `OPENALEX_API_KEY` | vazio | Opcional, amplia a cota do OpenAlex |
| `GNEWS_API_KEY` | vazio | Opcional, habilita a integração GNews |
| `FIRMS_MAP_KEY` | vazio | Opcional, habilita a NASA FIRMS |
| `CENTRAL_HTTP_TIMEOUT` | `15` | Timeout das requisições externas, em segundos |
| `CENTRAL_RATE_LIMIT_PER_MIN` | `60` | Requisições por minuto por IP nas rotas da Central |
| `CENTRAL_NEWS_REFRESH_HOURS` | `3` | Periodicidade de atualização de notícias |
| `CENTRAL_ARTICLES_REFRESH_HOURS` | `24` | Periodicidade de atualização de artigos |
| `CENTRAL_MONITORING_REFRESH_HOURS` | `24` | Periodicidade de atualização do monitoramento |
| `CENTRAL_SCHEDULER_ENABLED` | `false` | Flag de agendamento interno |

> A aplicação não inicia se `SECRET_KEY` estiver ausente, curta ou com o valor
> de exemplo.

## Executar a API

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

| Recurso | URL |
|---|---|
| API | `http://127.0.0.1:8000` |
| RapiDoc (principal) | `http://127.0.0.1:8000/docs` |
| Swagger UI | `http://127.0.0.1:8000/swagger` |
| ReDoc | `http://127.0.0.1:8000/redoc` |
| OpenAPI JSON | `http://127.0.0.1:8000/openapi.json` |
| Saúde | `http://127.0.0.1:8000/health` |

A documentação principal usa **RapiDoc**: navegação lateral por grupo, busca por
rota, console de requisições, autenticação persistente entre recarregamentos e
exemplos de payload e resposta.

## Autenticação e perfis de acesso

1. Cadastre um usuário em `POST /api/v1/auth/register`.
2. Faça login em `POST /api/v1/auth/login` e copie o `access_token`.
3. Envie o token nas rotas protegidas:

```http
Authorization: Bearer <access_token>
```

A resposta do login inclui `token_type` e `expires_in` (validade em segundos).
Ao receber `401`, faça login novamente.

### Perfis

| Ação | `funcionario` | `admin` |
|---|:---:|:---:|
| Consultar ocorrências e estatísticas | Sim | Sim |
| Cadastrar ocorrência | Sim | Sim |
| Editar ou excluir a **própria** ocorrência | Sim | Sim |
| Editar ou excluir ocorrência de **outro** usuário | Não | Sim |
| Listar usuários e alterar perfis | Não | Sim |

Regras importantes:

- O cadastro público sempre cria `funcionario`; o campo `perfil` enviado no
  corpo é ignorado.
- O administrador não altera o próprio perfil, e o sistema nunca fica sem ao
  menos um administrador.
- O responsável (`created_by`) é definido pelo token e não muda quando um
  administrador edita o registro. A última edição fica registrada em
  `updated_by`, `updated_by_nome` e `updated_at`.
- Para promover o primeiro administrador, use a [CLI](#linha-de-comando-cli).

## Referência de endpoints

Prefixo: `/api/v1`. Detalhes completos de payloads e erros estão no RapiDoc e
em [`docs/INTEGRACAO_FRONTEND.md`](docs/INTEGRACAO_FRONTEND.md).

### Autenticação

| Método | Rota | Acesso | Descrição |
|---|---|---|---|
| POST | `/auth/register` | Público | Cadastrar usuário |
| POST | `/auth/login` | Público | Autenticar e retornar JWT |
| GET | `/auth/me` | Bearer | Usuário autenticado |

### Ocorrências

| Método | Rota | Acesso | Descrição |
|---|---|---|---|
| GET | `/ocorrencias` | Bearer | Listar com filtros e paginação |
| POST | `/ocorrencias` | Bearer | Cadastrar ocorrência |
| GET | `/ocorrencias/{id}` | Bearer | Consultar por ID |
| PATCH | `/ocorrencias/{id}` | Responsável ou admin | Atualização parcial |
| DELETE | `/ocorrencias/{id}` | Responsável ou admin | Excluir |

Filtros da listagem:

- `tipo`: `queimada` ou `desmatamento`.
- `municipio`: busca parcial, sem diferenciar maiúsculas.
- `data_inicio` e `data_fim`: datas ISO inclusivas.
- `page`: página, a partir de `1` (padrão `1`).
- `page_size`: itens por página, de `1` a `100` (padrão `20`).

Resposta paginada:

```json
{
  "items": [],
  "total": 0,
  "page": 1,
  "page_size": 20,
  "pages": 0
}
```

O `PATCH` atualiza apenas os campos enviados; `PUT` não é aceito. A criação
retorna o cabeçalho `Location` do novo recurso.

### Usuários

| Método | Rota | Acesso | Descrição |
|---|---|---|---|
| GET | `/usuarios` | Admin | Listar contas com perfil |
| PATCH | `/usuarios/{id}/perfil` | Admin | Definir perfil `admin` ou `funcionario` |

### Estatísticas

| Método | Rota | Acesso | Descrição |
|---|---|---|---|
| GET | `/stats` | Bearer | Total de ocorrências, queimadas, desmatamentos e distribuição por município e por tipo |

### Assistente

| Método | Rota | Acesso | Descrição |
|---|---|---|---|
| POST | `/assistente` | Bearer | Perguntar ao assistente |

### Central de Informações Ambientais

| Método | Rota | Acesso | Descrição |
|---|---|---|---|
| GET | `/central/destaques` | Público* | Visão consolidada da página inicial |
| GET | `/central/noticias` | Público* | Notícias paginadas com filtros |
| GET | `/central/artigos` | Público* | Biblioteca científica |
| GET | `/central/monitoramento` | Público* | Indicadores oficiais por estado |
| GET | `/central/busca` | Público* | Busca unificada |
| GET | `/central/status` | Público | Painel de saúde e integrações |
| POST | `/central/atualizar` | Bearer | Dispara coleta sob demanda |

\* Rotas com limite de requisições por IP (`CENTRAL_RATE_LIMIT_PER_MIN`).

## Central de Informações Ambientais

Módulo que reúne, normaliza e mantém em **cache local** informações de fontes
jornalísticas, científicas e institucionais, com prioridade para a Amazônia
Legal e o Pará. A leitura sempre ocorre sobre o banco local; a coleta externa é
feita por atualização (CLI ou `POST /central/atualizar`).

| Categoria | Fontes | Chave |
|---|---|---|
| Notícias | Feeds RSS configuráveis em `config/fontes_rss.json` | Não |
| Notícias | GNews API v4 | `GNEWS_API_KEY` (opcional) |
| Artigos | OpenAlex (incl. SciELO) e Crossref | `OPENALEX_API_KEY` (opcional) |
| Monitoramento | INPE Queimadas (focos de calor diários) | Não |
| Monitoramento | TerraBrasilis: DETER e PRODES | Não |
| Monitoramento | NASA FIRMS (VIIRS/MODIS) | `FIRMS_MAP_KEY` (opcional) |

Princípios do módulo:

- **Sem dados simulados**: quando uma fonte está indisponível, o status da
  integração reflete a falha real.
- **Deduplicação** por URL normalizada, DOI e identificador original.
- **Conectores seguros**: validação anti-SSRF, sanitização de HTML, proteção
  contra entidades XML (XXE) e timeouts configuráveis.
- **Distinção metodológica** entre alertas (DETER) e taxas consolidadas (PRODES).

Para fontes, limitações, obtenção de chaves e como adicionar novas fontes,
consulte [`docs/CENTRAL_INFORMACOES.md`](docs/CENTRAL_INFORMACOES.md).

## Assistente de IA

`POST /api/v1/assistente` recebe uma pergunta sobre o uso do sistema e responde
por meio do OpenRouter.

Requisição:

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

- `mensagem`: obrigatória, até 1.000 caracteres (espaços nas bordas são
  ignorados). `historico`: no máximo as 6 últimas mensagens, com `role`
  `user` ou `assistant`.
- O contexto é montado a partir de [`docs/GUIA_ANALISTA.md`](docs/GUIA_ANALISTA.md)
  e das estatísticas agregadas do banco. Descrições de ocorrências individuais
  e dados pessoais **não** são enviados ao provedor.
- O assistente apenas orienta: não cria, edita nem exclui dados e não substitui
  a avaliação técnica ou legal do analista.
- Limites por usuário: 1 pergunta a cada 3 segundos e 40 por dia, além da cota
  gratuita do OpenRouter.
- Erros tratados: `429` (limite atingido), `502` (falha do provedor) e `503`
  (desativado, sem chave, chave inválida ou indisponível).

## Linha de comando (CLI)

```powershell
.\.venv\Scripts\python.exe -m app.cli <comando>
```

| Comando | Descrição |
|---|---|
| `atualizar [--fonte todas\|noticias\|artigos\|monitoramento]` | Executa a coleta da Central e imprime o resumo em JSON |
| `status` | Exibe o painel de saúde e o status das integrações |
| `perfil --email <email> --perfil <admin\|funcionario>` | Define o perfil de uma conta |

Exemplos:

```powershell
# Promover a primeira conta administradora (bootstrap ou recuperação)
.\.venv\Scripts\python.exe -m app.cli perfil --email maria@example.com --perfil admin

# Atualizar apenas notícias (indicado a cada 3 horas)
.\.venv\Scripts\python.exe -m app.cli atualizar --fonte noticias

# Atualizar tudo (indicado 1 vez ao dia)
.\.venv\Scripts\python.exe -m app.cli atualizar
```

O comando `atualizar` foi pensado para ser chamado pelo **Agendador de Tarefas
do Windows** ou pelo **cron**, nas periodicidades indicadas acima.

## Banco de dados e migrações

- SQLite em `data/ecomonitor.db`, criado automaticamente.
- Tabelas: `users`, `ocorrencias` e as tabelas da Central (`Noticia`,
  `ArtigoCientifico`, `DadoAmbientalOficial`, `IntegracaoStatus`,
  `IntegracaoLog`).
- `ocorrencias.created_by` referencia `users.id` (integridade referencial).
- [`app/db/migrations.py`](app/db/migrations.py) aplica migrações leves e
  **idempotentes** em bancos já existentes, adicionando colunas introduzidas
  depois da primeira versão (`users.perfil`, `ocorrencias.updated_by`,
  `updated_by_nome`, `updated_at`) e seus índices. Não é necessário executar
  nada manualmente: elas rodam na inicialização.

## Testes

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Os testes usam um banco SQLite em memória e não alteram o banco local. As
chamadas externas (OpenRouter e fontes da Central) são simuladas. A suíte cobre:

- autenticação, cadastro, duplicidade de email, tokens inválidos e expirados;
- CRUD de ocorrências, paginação, filtros, permissões e validações;
- gestão de usuários e perfis;
- estatísticas;
- Central de Informações Ambientais;
- migrações do banco;
- documentação OpenAPI;
- assistente de IA (sucesso, validação, limites, chave ausente, desativado,
  timeout, cota e resposta vazia).

## Scripts utilitários

### Dados de demonstração

`scripts/seed_exemplos.py` cadastra 40 ocorrências fictícias (20 queimadas e 20
desmatamentos) nos últimos 12 meses, marcadas com o prefixo `[exemplo]` na
descrição para não se confundirem com dados reais. Por padrão são vinculadas ao
usuário de id 2.

```powershell
# Cadastra os 40 exemplos (não duplica se já existirem)
.\.venv\Scripts\python.exe scripts\seed_exemplos.py

# Remove somente os registros marcados com [exemplo]
.\.venv\Scripts\python.exe scripts\seed_exemplos.py --limpar

# Remove os exemplos e cadastra novamente
.\.venv\Scripts\python.exe scripts\seed_exemplos.py --recriar
```

Use `--usuario-id N` para vincular os exemplos a outro usuário. Ocorrências
reais não são alteradas nem removidas.

### Teste de carga

`scripts/load_test.py` mede latência em concorrência sobre as rotas da Central.
A URL base é definida por `BENCHMARK_BASE_URL` (padrão `http://127.0.0.1:8001`).

```powershell
$env:BENCHMARK_BASE_URL = "http://127.0.0.1:8000"
.\.venv\Scripts\python.exe scripts\load_test.py
```

## Segurança

- Senhas protegidas com Bcrypt; nunca armazenadas em texto puro.
- JWT assinado com `SECRET_KEY` do ambiente, com validação de força na
  inicialização.
- Perfis `admin` e `funcionario` verificados no backend a cada requisição.
- Autoria definida pelo token, nunca pelo corpo da requisição.
- Validação de email, senha, UF, datas e coordenadas.
- CORS restrito às origens configuradas, sem curinga com credenciais.
- Rate limit por IP nas rotas da Central e limites por usuário no assistente.
- Conectores externos com proteção anti-SSRF, sanitização de HTML e proteção
  contra XXE.
- Chaves de terceiros (OpenRouter, GNews, FIRMS, OpenAlex) ficam somente no
  `.env` do backend; o frontend nunca as vê.
- O assistente envia ao provedor apenas a pergunta, um histórico curto e
  estatísticas agregadas.
- `.env`, `.venv` e bancos locais são ignorados pelo Git.

## Disponibilização externa

Para expor a API temporariamente, por exemplo em uma apresentação, use o
Cloudflare Tunnel:

```powershell
winget install --id Cloudflare.cloudflared --exact
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
cloudflared tunnel --url http://127.0.0.1:8000
```

Use a URL pública gerada como base da API no frontend e inclua-a em
`CORS_ORIGINS` se necessário. Túneis rápidos são temporários: encerre o processo
ao final. Se `cloudflared` não for reconhecido, reabra o terminal ou use o
caminho completo `C:\Program Files (x86)\cloudflared\cloudflared.exe`. Detalhes
em [`docs/INTEGRACAO_FRONTEND.md`](docs/INTEGRACAO_FRONTEND.md#8-cloudflare-tunnel).

## Documentação complementar

| Documento | Conteúdo |
|---|---|
| [`docs/INTEGRACAO_FRONTEND.md`](docs/INTEGRACAO_FRONTEND.md) | Integração com o Streamlit: requisições, respostas, erros, filtros e exemplos com `requests` |
| [`docs/CENTRAL_INFORMACOES.md`](docs/CENTRAL_INFORMACOES.md) | Arquitetura, fontes, limitações, variáveis e operação da Central |
| [`docs/GUIA_ANALISTA.md`](docs/GUIA_ANALISTA.md) | Guia de uso do sistema e base de conhecimento do assistente |

## Contribuição

1. Crie uma branch a partir da `main` (`feat/...`, `fix/...`, `docs/...`).
2. Faça commits pequenos e descritivos.
3. Execute `pytest` antes de enviar.
4. Integre à `main` por merge ou Pull Request.
