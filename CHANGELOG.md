# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/); versões em SemVer.

## [Não lançado]

### Mudado

- **A mensagem pública não exibe a Matos Soares nem o texto do lecionário** (plano §13.3 e
  §13.4, [ADR-013](docs/adr/013-inscricao-publica-e-perfis.md)). Com o repositório público,
  `[licencas]` no `settings.toml` (`exibir_ms = false`, `exibir_texto_liturgia = false`) faz o
  seguinte:
  - As passagens da MS saem na BLIVRE, pelas mesmas referências canônicas: o Sl 22 da Vulgata
    sai como Sl 23, e um versículo que a MS funde com o seguinte traz os dois.
  - O deuterocanônico, que a BLIVRE não tem, aparece só com a referência ("texto não reproduzido
    aqui; leia na sua Bíblia") e nunca como a passagem principal.
  - O Evangelho do dia sai na BLIVRE, numerado, com o link das leituras na íntegra na CNBB. A
    Palavra da Semana leva o mesmo link.
  - O texto que a mensagem não exibe não vale como fonte de citação na V3, e o rodapé só atribui
    as traduções exibidas.

  Com `true`, para uso pessoal num repositório privado, a mensagem fica como antes.
- **Agendamento na hora certa por disparo externo:** de 13/11 a 18/12/2026, o agendamento do
  GitHub começou a Palavra do Dia de 6 a 22 horas depois das 06:40 (34 de 35 execuções; mediana
  de 9,5 h), e 01/12 e 14/12 ficaram sem mensagem. O guia (seção 10) mostra como disparar os
  workflows pela API (`workflow_dispatch`, com um token fine-grained só com `Actions: Read and
  write`), pelo `crontab` de uma máquina sempre ligada ou por um serviço de cron pela web; o
  agendamento do GitHub fica de reserva ([ADR-009](docs/adr/009-github-actions-estado-em-branch.md),
  adendo).
- Actions atualizadas (PRs #1 a #3 do Dependabot): `actions/checkout@v7`, `astral-sh/setup-uv@v7`
  e `actions/cache@v6`, todas em Node 24, o que acaba com o aviso "Node.js 20 is deprecated" das
  execuções. O Dependabot passa a juntar as atualizações das actions num PR só: em PRs separados,
  as linhas vizinhas dos workflows entravam em conflito.

- **Entrega por e-mail, com o Telegram provisoriamente desligado:** a Palavra do Dia sai da
  conta de e-mail de quem envia, por SMTP (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USUARIO`,
  `SMTP_SENHA`, `EMAIL_REMETENTE`, `EMAIL_DESTINATARIOS`, `EMAIL_ADMIN`), um e-mail por
  destinatário, em HTML com o texto puro junto; a Palavra da Semana leva o gráfico em anexo.
  STARTTLS na 587 ou SSL na 465, e sem TLS a senha não vai. Os alertas de falha e de
  contingência vão ao `EMAIL_ADMIN` (sem ele, a quem envia). `[entrega] telegram = false` e
  `email = true` são o novo padrão; `telegram = true` religa o Telegram, cujo código continua.
  O `fiatlux configurar` pergunta o e-mail no lugar do token do bot: no Gmail, preenche
  `smtp.gmail.com` e explica a senha de app; nos outros, pergunta servidor e porta. Ele entra na
  conta e manda um e-mail de teste antes de gravar, e depois confere a conta a cada execução,
  sem enviar nada. O `configurar` pergunta o e-mail sempre (sem e-mail, Enter = configurar; com
  e-mail, se quer trocar), e sem ele o resumo não fecha em "Tudo pronto". `configurar --email`
  (`configurar.ps1 -Email`, `configurar.sh --email`) faz só a etapa do e-mail, com Enter
  mantendo o valor atual. Os workflows recebem os secrets do e-mail. No banco de estado (que vai para a
  branch `estado`), o destinatário de e-mail fica só como `email:` e 12 caracteres do SHA-256 do
  endereço ([ADR-007](docs/adr/007-telegram-e-markdown.md), adendo).
- **Redação pedida em estrutura, não em contagem de palavras:** o molde da resposta mostra a
  descrição de cada campo (`"<um parágrafo de 3 a 4 frases sobre o momento>"`), e a reflexão é
  pedida como a lista dos 4 parágrafos, cada um com o seu papel (a passagem principal com o
  `{{P1}}`, o Evangelho, o momento, o convite), juntada depois num texto só. Uma revisão por
  comprimento diz quanto falta, o que acrescentar a cada parágrafo e manda o texto anterior para
  ampliar; os campos que já estavam certos voltam com o pedido de repeti-los iguais (reescritos
  do zero, encolhiam).
- **LLM local, sem APIs de terceiros ([ADR-012](docs/adr/012-llm-local-por-api-http.md)):** o
  Fiat Lux fala com um servidor de LLM pela API HTTP (`POST /v1/chat`, `GET /v1/models`,
  `Authorization: Bearer`). URL, chave e modelos ficam só no `.env` (`FIATLUX_LLM_URL`,
  `FIATLUX_LLM_CHAVE`, `FIATLUX_LLM_MODELO` e os específicos por tarefa) e, no CI, em secrets e
  variables. Quem clonar aponta para o servidor que quiser. Sem modelo configurado, vale o padrão
  do servidor; sem URL, o `--dry-run` usa o cliente offline.
- **Saída estruturada pelo prompt:** a API não tem modo JSON. Um molde da resposta, gerado do
  esquema Pydantic, vai no prompt de sistema (com o JSON Schema cru, o `qwen3:8b` devolvia
  `{"properties": {…}}`). A resposta é extraída (tolera `<think>`, cercas de código, texto em
  volta e um único campo embrulhando tudo) e validada. Fora do formato, o pedido é refeito com
  o erro explicado.
- **Temperatura por tarefa** no lugar do esforço (classificação 0,1 · consultas 0,3 · seleção
  0,2 · redação 0,7 · juiz 0) e `max_tokens` até 8192, o teto da API.
- **Fila do servidor:** 429 e 503 esperam o `Retry-After`, até 15 min somados por execução. Os
  workflows diário e semanal passaram a 45 e 60 min, porque o servidor atende um pedido por vez.

### Adicionado

- **Homepage no GitHub Pages** (<https://icar0s.github.io/Fiat-Lux/>; `site/index.html`,
  workflow `pages.yml`; [ADR-013](docs/adr/013-inscricao-publica-e-perfis.md), fase 4).
  - A capa traz a motivação do projeto: unir os cristãos de todas as tradições como um só
    povo, diante dos ataques à fé (Jo 17,21).
  - Logo abaixo vem a inscrição, com o e-mail e o consentimento. A tradição é opcional e fica
    recolhida: "Para todos os cristãos" (o padrão, que vale como ecumênico), católica ou
    evangélica.
  - O botão abre um e-mail pronto (`INSCREVER`, ou `INSCREVER <perfil>` se a pessoa escolheu
    uma tradição) para o endereço que envia a Palavra, e mostra o endereço e o assunto para
    copiar.
  - A página avisa que, por enquanto, todos recebem a mesma mensagem, guiada pela liturgia
    católica, e que as outras versões estão em revisão.
  - Até a fase 3, as inscrições chegam à caixa de entrada e entram à mão no
    `EMAIL_DESTINATARIOS`. O workflow só publica quando `site/` muda.
- **Texto adequado a cada perfil** ([ADR-013](docs/adr/013-inscricao-publica-e-perfis.md), fase
  1). No evangélico e no ecumênico:
  - A redação e os extras da semana recebem as instruções do perfil (`instrucoes` em
    `config/perfis.yaml`), e a redação não recebe a celebração do dia (santos e memórias).
  - A linha litúrgica mostra só o tempo e a semana.
  - A V7 reprova os `termos_vetados` do perfil ("Nossa Senhora", "rogai por nós", "santo do
    dia"…), e a revisão pede o texto sem eles.
  - A oração de contingência termina como a tradição costuma (`oracao_fim`: "Em nome de Jesus.
    Amém." no evangélico).

  O plano de leitura da semana passa a comparar as passagens pelas referências canônicas, que
  não mudam com a tradução.
- **Configuração em um comando:** `configurar.ps1` (Windows PowerShell 5.1+) e `configurar.sh`
  (Linux/macOS, bash 3.2+). Acham o `uv` (PATH, instalador oficial, winget, scoop, chocolatey,
  `pip`/`pipx` de qualquer Python, conda) ou instalam o oficial. No Windows, põem a pasta dele
  no PATH do usuário (registro, sem duplicar, preservando `REG_EXPAND_SZ`). Escolhem o modo
  (completo se os modelos neurais já estiverem instalados ou baixados), rodam `uv sync` e
  chamam `fiatlux configurar`. Avisam sobre caminhos longos demais no Windows.
- **`fiatlux configurar`:** cria o `.env`, pergunta (opcionalmente) a URL e a chave do servidor
  de LLM e configura o Telegram (confere o token com `getMe`, acha os `chat_id` com `getUpdates`
  e manda uma mensagem de teste). Confere o servidor sem gerar texto (`GET /v1/models`): chave,
  URL, se os modelos de cada tarefa existem e estão baixados, e a janela de contexto. Uma chave
  recusada ou uma URL errada podem ser corrigidas na hora. Monta a base bíblica só se a validação
  falhar e reconstrói o índice só se ele faltar, estiver incompleto ou não combinar com o modo.
  Termina com uma Palavra do Dia de teste (`--dry-run`; com o cliente offline enquanto o LLM não
  responde), um resumo, o que falta para a mensagem sair completa e o veredito na última linha
  ("Tudo pronto." só quando é verdade). Pode ser repetido; não pergunta nada sem um console de
  verdade (no Windows, `isatty()` também é verdadeiro para o `NUL`).
- **`ErroPermanente` e disjuntor no cliente de LLM:** chave recusada, URL errada, servidor
  inalcançável depois de três tentativas e fila esgotada não passam tentando de novo. Na primeira
  falha, o cliente para de chamar o servidor até o fim da execução (um modelo inexistente fecha
  só aquele modelo), e as etapas vão direto às reservas. Sem o modelo de geração, a busca e o
  rerank (≈ 1 min em CPU) são pulados, porque o fallback sairia de qualquer jeito. Os avisos dizem
  o motivo uma vez, no topo ("LLM indisponível nesta execução: …"), e o alerta ao administrador
  traz o mesmo motivo.
- **Visual do terminal:** o `configurar.ps1`, o `configurar.sh` e o `fiatlux configurar` abrem
  com o logo FIAT LUX em degradê dourado e um quadro com a pasta; cada etapa tem `●` e linhas
  com `✓ · ! ✗`; o que demora mostra um indicador animado com a etapa e o tempo (a
  demonstração acompanha o pipeline: notícias, busca, redação…) ou uma barra de progresso
  (índice); o resumo é uma tabela com ícones, e o veredito, um painel com os próximos passos.
  A Palavra do Dia aparece formatada num painel (títulos, citações e listas; links pelo nome
  da fonte, sem a URL inteira) e a verificação V1 a V8 numa linha. RGB onde o terminal
  entende ANSI, 16 ou 256 cores nos outros; sem terminal ou com `NO_COLOR`, texto simples.
- **LLM mais leve:** `FIATLUX_LLM_SEM_RACIOCINIO` põe uma marca (no qwen3, `/no_think`) no fim
  dos pedidos, para o modelo responder sem raciocinar antes (a lista de tarefas fica em
  `tarefas_sem_raciocinio`). As etapas com reserva sem o LLM esperam a vez por até 2 min cada
  e 5 min somados (`espera_max_opcional_s`, `tempo_max_opcionais_s`) e não entram em fila
  longa. A classificação manda lotes menores: os 8 grupos mais relevantes de cada escopo, com 3
  manchetes cada (eram 15 e 5).
- **Andamento do LLM:** na Palavra do Dia e na demonstração do `configurar`, o indicador mostra
  o pedido em curso e há quanto tempo (`LLM: classificando as notícias 0:38`), a espera pela vez
  no servidor e os pedidos refeitos por causa do formato.
- Guia e README: configuração automática como caminho recomendado, o contrato da API do LLM
  (guia, seção 8) e problemas novos na tabela (uv fora do PATH, política de execução, PATH no VS
  Code, `.venv` em uso, chave recusada, URL errada, servidor inalcançável, modelo que falta,
  resposta fora do formato).

### Removido

- Claude e o SDK `anthropic`: `ClienteClaude`, `ANTHROPIC_API_KEY`, o esforço por tarefa
  (`output_config.effort`), o fallback server-side, o tratamento de recusas (`refusal`) e os
  preços dos modelos Claude (a tabela de preços fica vazia: custo zero num servidor local). Sem o
  SDK, o caminho mais longo da `.venv` no modo leve caiu de ~165 para 117 caracteres.

### Corrigido

- **A BLIVRE trazia, no texto do NT, a referência da citação do AT:** a fonte cola a nota no
  versículo ("… eu sou santo. Levítico 11:44-45"; em Jo 1,23, "'Endireitai o caminho do
  Senhor', Isaías 40:3 como disse o profeta Isaías"), e a regra `nota_numerica_final` cortava
  só o número, deixando "Levítico 19:" no fim. Eram 194 versículos, 81 deles nos Evangelhos, e a
  BLIVRE agora é o texto exibido em todos os perfis. As regras `referencia_citacao` e
  `referencia_citacao_solta` da limpeza tiram a nota. A MS, o mapa de versificação, as lacunas e
  os ids não mudam. Vale a partir do próximo índice: rode o workflow `construir-indice.yml`.
- **Medidor sem um escopo derrubava a Palavra do Dia:** quando o RSS de um escopo falhava (o
  Google News respondeu 429 aos runners do GitHub), o template quebrava em `medidor.regional`
  (StrictUndefined), e a mensagem, já aprovada em V1–V8, saía em contingência: foram 4 das 5
  contingências de 13/11 a 18/12/2026 (16/11, 03/12, 10/12 e 11/12). Agora a linha do medidor
  mostra só os escopos medidos.
- **Semanal atrasada para o domingo preparava a semana seguinte:** a de sábado, 12/12, rodou no
  domingo e saiu como a semana 51, e a semana 50 ficou sem mensagem. Agora vale o sábado da
  semana ISO do dia em que roda (de segunda a domingo), como no `--semana`.
- **Diária atrasada para a madrugada pulava um dia:** a execução agendada que começava depois da
  meia-noite preparava o dia em que rodava, e o anterior ficava sem mensagem (01/12 e 14/12/2026).
  Agora a que começa antes das 06:40 é a reserva de ontem e prepara ontem, se faltou; com o
  disparo externo no horário, ela também não adianta a Palavra de hoje para a madrugada.
- **Execução repetida gerava tudo de novo:** a que achava o dia já entregue só descobria isso no
  fim, depois de ~10 min de servidor de LLM, e sobrescrevia em `saidas/` o texto entregue por um
  que ninguém recebeu (13/11 e 16/12, que voltaram ao texto entregue). Agora ela confere antes de
  começar e termina em segundos (status `ja_enviada`, sem abrir execução no estado); o
  `--dry-run` e o `--sem-envio` geram como antes. A semanal também grava no estado o motivo da
  contingência.
- **Toda Palavra do Dia com o LLM local saía em contingência:** os modelos pequenos
  (`qwen2.5-coder:7b`, `qwen3:8b`) escolhiam passagens válidas, mas respondiam com a referência
  ("Lc 17,16") ou o texto do candidato no lugar do id, e nunca escreviam o `{{P1}}`. Agora a
  referência ou o texto de um único candidato da lista valem como o id dele, e o `{{P1}}`
  esquecido entra depois da frase da reflexão que cita a passagem principal (ou fala do livro
  dela; sem nenhuma, depois da primeira frase); repetições viram a referência, e marcadores
  desconhecidos saem ([ADR-004](docs/adr/004-conjunto-fechado-placeholders.md), adendo). O texto
  bíblico continua vindo só da base, e V2/V3 continuam bloqueando o que estiver fora do conjunto.
  Medido em 11/11/2026, com coleta de notícias: com o `qwen3:8b` sem raciocínio na seleção, na
  redação e no juiz (e o `qwen2.5-coder:7b` na classificação), a Palavra do Dia passou na
  verificação (8/8) em 7 min 29 s; com o `qwen2.5-coder:7b` em tudo, só em 1 de 3 execuções, porque
  a reflexão fica abaixo do mínimo (guia, seção 8, "Qualidade com modelos pequenos"). Os workflows
  passam também `FIATLUX_LLM_MODELO_JUIZ` e `FIATLUX_LLM_SEM_RACIOCINIO` (variables).
- A reflexão que vem num bloco só é dividida em parágrafos de 3 frases na montagem (antes de o
  `{{P1}}` virar a citação, que tem pontos dentro).
- **Execução presa por mais de uma hora com o servidor de LLM atrás de um proxy:** com um
  modelo que raciocina (cerca de 3 min por pedido) e um proxy que desiste em 120 s (Cloudflare,
  524), cada pedido era cortado e repetido duas vezes, e o servidor, que continua gerando depois
  do corte, processava os três. Agora o corte não se repete, o pedido seguinte espera o servidor
  ficar livre (`GET /v1/status`, quando existe) e, no segundo corte do mesmo modelo, ele fica de
  fora da execução: o motivo aparece uma vez, no topo dos avisos, e o resumo do `configurar` diz
  o que fazer ("lento demais para o proxy"). Medido: a classificação de 8 grupos de notícias leva
  40 s num modelo de 7B que não raciocina; num de 4B que raciocina, passava de 2 min e era
  cortada.
- Ruído do Hugging Face na saída: as linhas `HTTP Request: … 404` vinham do logger `httpx2`
  (o cliente HTTP do `huggingface_hub` 2.x), e o aviso de "unauthenticated requests" é um
  cabeçalho do servidor. Agora `httpx2` fica em WARNING e `HF_HUB_VERBOSITY` é `error` por
  padrão; erros continuam aparecendo.
- O traceback de uma falha ia para o console junto com a mensagem de contingência; agora fica no
  log JSON e, no console, só com `--verboso`.
- A seleção de passagens, depois de uma falha da API, repetia o pedido dizendo ao modelo que
  "a resposta anterior foi inválida", e o aviso dizia "inválida" quando a causa era a rede.
- Barras "Loading weights" do transformers 5 a cada modelo carregado; as barras de download do
  `huggingface_hub` continuam.
- No `configurar`, os avisos de log repetiam o que o resumo já diz: durante o comando, o console
  só mostra erros (com `--verboso` ou `--json-logs`, nada muda).
- Aviso do GDELT sem repetição: `GDELT recusou por limite de taxa (429); notícias só do RSS`.

## [0.1.0] — 2026-11-09

Primeira implementação do [plano](plano.md), fases F0–F8 (nome definitivo: **Fiat Lux**; o
plano usava "Lâmpada" como nome provisório).

### Adicionado

- **F0 Fundação:** projeto Python 3.12 + uv, CLI `fiatlux` (Typer), configuração com
  pydantic-settings + `config/settings.toml`, logs estruturados (structlog), ruff, mypy (estrito
  no núcleo), pre-commit, justfile, workflows do GitHub Actions, ADRs 001–010.
- **F1 Corpus:** catálogo de 73 livros (USFM, siglas CNBB/MS/BLIVRE, OSIS); download fixado por
  commit + SHA-256; ingestão MS e BLIVRE; limpeza determinística com contadores; títulos de
  salmos separados; duplicados resolvidos (automático + manual); versificação em três camadas
  (tabelas ubsicap + alinhamento MS↔BLIVRE + correções manuais) com 99,94% dos versículos
  protocanônicos com confiança ≥ 0,8; 165 lacunas classificadas (0 abertas); referências
  cruzadas (344 mil); parser de referências litúrgicas validado em 1.560 referências reais;
  repositório de consultas; exportação de 2.523 capítulos em Markdown (Obsidian); relatório
  `docs/qualidade-corpus.md`.
- **F2 Liturgia:** cliente da API v2 com retry, calendário litúrgico local (Páscoa, Advento,
  ciclos, regras do Brasil; 100% de acerto de tempo/semana em 2026–2027), serviço com cache,
  prefetch de 7 dias, fallback local e canário de contrato.
- **F3 Notícias:** GDELT (ArtList/Timeline, tratamento do 429 em texto) e RSS por escopo,
  normalização, deduplicação, clusterização aglomerativa, classificação pastoral (P1, com
  reserva por palavras-chave e saneamento contra injeção) e Índice de Tensão com composto
  renormalizado.
- **F4 RAG:** perícopes por família de livro (16.703), índice FTS5 + vetores (sqlite-vec),
  embeddings `multilingual-e5-base` ou lexical (TF-IDF + LSA), busca híbrida com RRF, rerank
  (`bge-reranker-v2-m3` ou lexical), boosts A/T/X/Q/P, MMR e recorte de 1–5 versículos.
- **F5 Agente:** `LLMClient` (Claude com saída estruturada, esforço por tarefa, cache de prompt e
  fallback de recusa; offline determinístico; cache por hash), prompts P1–P6 versionados com
  hash, contexto do dia, consultas, seleção em conjunto fechado, redação com placeholders,
  verificação V1–V8, fallback seguro e template da mensagem diária.
- **F6 Entrega:** arquivo em `saidas/`, Telegram (HTML, divisão, allowlist, reenvio sem
  formatação, feedback por `getUpdates`), e-mail (SMTP), idempotência e alerta ao admin.
- **F7 Avaliação:** goldens de referências (1.560), recuperação (40 casos) e adversariais (15),
  testes metamórficos MR1/MR3/MR4/MR6, E2E em dias congelados e relatório HTML/JSON.
- **F8 Semanal:** temas recorrentes, gráfico de 7 dias (matplotlib), Palavra da Semana,
  plano de leitura ligado ao Evangelho de cada dia (perícope inteira, sem repetir o próprio
  Evangelho) e perguntas para partilha. Os temas só aparecem com o resumo neutro do P1 quando
  não citam política; senão, e sempre que a classificação caiu na reserva por palavras-chave,
  aparece o nome da categoria pastoral (nunca a manchete crua).

- **Documentação:** [guia do usuário](docs/guia-do-usuario.md) (instalação, primeira execução,
  comandos, Telegram, agendamento, problemas comuns), runbook e ADRs 001–011. O roteiro de
  primeira execução do README foi validado num clone limpo.
- Sem `ANTHROPIC_API_KEY` e fora do `--dry-run`, cada etapa de LLM usa a sua reserva com um aviso
  claro, e a mensagem sai como fallback (antes: erro interno do SDK).

### Medições

- Avaliação completa: parser 100% (1.560 referências), adversariais 15/15, MR1/MR3/MR4/MR6,
  E2E em 30 dias congelados com 0 citação inválida e 0% de fallback.
- Recuperação abaixo das metas do plano (recall@10 0,33/0,36 e nDCG@10 0,42/0,46 com o
  cross-encoder; acerto@10 0,90/0,975). Ablação lexical × neural no ADR-010.

### Desvios do plano (detalhes nos ADRs)

- `temperature` não é mais aceito pela API (versão 2026-10-21); as temperaturas do plano
  viraram níveis de `output_config.effort` (ADR-008).
- O GDELT recusou todas as requisições deste IP (429); o RSS cobre os três escopos (ADR-005).
- Formatos reais de referência e do calendário diferem do documentado; o parser e o serviço
  foram ampliados a partir de 730 dias reais da API (ADR-006).
- As manchetes são agrupadas por TF-IDF das manchetes do dia (limiar 0,80), não pelos
  embeddings do RAG. Com o e5 e o limiar 0,35 do plano, cada escopo virava um único grupo
  (ADR-011).
- O rerank neural usa só as 4 primeiras consultas: resumo do Evangelho e consultas do LLM
  (`rag.max_consultas_rerank`). Isso mantém a execução diária abaixo de 10 min em CPU
  (RNF-06).
