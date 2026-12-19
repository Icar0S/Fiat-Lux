# ADR-013: Inscrição pública pelo site, lista cifrada no estado e uma mensagem por perfil

- **Status:** aceito (2026-12-19). Implementação em fases (abaixo).

## Contexto

O dono do projeto quer uma página no GitHub Pages em que qualquer pessoa se inscreva com o
e-mail e escolha o perfil (católico, evangélico ou ecumênico), entrando sozinha na lista de
envio. Isso realiza dois itens do backlog do plano (§17): o site estático e o multiusuário com
preferências.

- **O GitHub Pages só publica arquivos estáticos:** não recebe formulário.
- **A lista não pode ser o secret `EMAIL_DESTINATARIOS`.** Escrever nele exigiria um token na
  página, que qualquer visitante copiaria. Além disso, um secret não pode ser lido de volta,
  então não há como acrescentar alguém sem guardar a lista inteira em outro lugar.
- **O estado é público** (branch `estado` de um repositório público). O rótulo de hoje,
  `email:` + SHA-256 do endereço, pode ser recalculado por quem conhece o e-mail. Com o perfil
  ao lado, ele revelaria a religião da pessoa, que a LGPD trata como dado sensível (art. 5º,
  II, e art. 11: consentimento específico e destacado).
- **Licenças (plano §13.3 e §13.4):** numa versão pública, não se exibe o texto da Matos
  Soares até a confirmação da licença (domínio público previsto para 01/01/2028), nem o texto
  do lecionário, que é da CNBB (só a referência e um link para a fonte oficial).
- Uma conta Gmail pessoal envia para algumas centenas de destinatários por dia.
- Os perfis existem desde a F1 (`config/perfis.yaml`: tradução, cânon e rótulos; V7;
  anti-repetição por perfil), mas só o católico rodou até aqui.

## Decisão

1. **Inscrição por e-mail, sem serviço novo.** A página abre um e-mail pronto
   (`INSCREVER evangelico`) para o endereço que já envia a Palavra, que passa a ser público. Um
   workflow leve, `inscricoes.yml`, disparado de hora em hora pelo cron-job.org, lê a caixa por
   IMAP (com a mesma senha de app do SMTP) e só toca nas mensagens com esses comandos. Ele
   confere a autenticação do remetente (`Authentication-Results`: DMARC, SPF ou DKIM),
   processa `INSCREVER`, `PERFIL` e `SAIR` e responde. Todo envio leva, no rodapé, os links de
   sair e de trocar de perfil, e o cabeçalho `List-Unsubscribe` (mailto).
   *Complemento (2026-12-19):* o site põe a unidade dos cristãos em primeiro plano, e a
   tradição é uma personalização opcional. Sem tradição escolhida, o assunto é só `INSCREVER`,
   que vale como ecumênico ("para todos os cristãos").
2. **Lista cifrada no estado.**
   - A tabela `inscritos` guarda o e-mail cifrado (Fernet, com a chave no secret
     `FIATLUX_CHAVE`), o perfil e a data do consentimento.
   - Os rótulos dos destinatários passam a ser HMAC-SHA256 com essa chave. A idempotência
     continua aceitando o rótulo antigo, para não reenviar no dia da troca.
   - O `EMAIL_DESTINATARIOS` continua como lista fixa, com perfil opcional (`email:perfil`).
3. **Teto de 300 destinatários** (fixos e inscritos). Acima dele, a inscrição recebe uma
   resposta de lista cheia, e o admin recebe um aviso.
4. **Uma mensagem por perfil com destinatários, na mesma execução.** Liturgia, notícias e
   medidor são calculados uma vez; a busca, a seleção, a redação e a verificação, por perfil.
5. **Texto adequado a cada tradição.**
   - Nos perfis evangélico e ecumênico, a redação recebe instruções do perfil e não recebe a
     celebração do dia (santos). A V7 reprova os termos vetados do perfil, como "Nossa
     Senhora" ou "rogai por nós".
   - A linha litúrgica mostra só o tempo e a semana.
   - A oração de contingência termina como a tradição costuma ("Em nome de Jesus" no
     evangélico).
6. **Licenças** (`[licencas]` no `settings.toml`: `exibir_ms = false`,
   `exibir_texto_liturgia = false`).
   - Logo depois da busca, as passagens da MS são trocadas pelas mesmas referências canônicas
     na BLIVRE.
   - Um deuterocanônico, que não está na BLIVRE, aparece só com a referência e nunca como
     passagem principal.
   - O Evangelho do dia sai na BLIVRE, com um link para as leituras na CNBB.
7. **Revisão humana antes de abrir (D10):** um pastor revisa amostras do perfil evangélico, e a
   abertura é gradual.

## Consequências

- **Ganhos:**
  - Não entra nenhum serviço novo, e o site não carrega token.
  - O endereço de quem se inscreve já vem confirmado, porque a pessoa escreveu dele.
  - E-mail e perfil não ficam legíveis no repositório.
- **Perdas da inscrição por e-mail:**
  - A pessoa não digita o e-mail na página: recebe no endereço de onde escreveu.
  - A inscrição leva até uma hora para valer.
  - O endereço que envia fica público.
  - O workflow lê a caixa dessa conta, mas só as mensagens com os comandos.
- **Perda no perfil católico:** a mensagem deixa de mostrar a MS e o texto do lecionário até a
  licença ser confirmada.
- **Execução mais longa:** com três perfis, o limite de tempo do workflow da diária sobe de 45
  para 90 minutos.
- **Histórico do git:** as versões antigas da lista cifrada continuam lá. Trocar a chave torna
  essas cópias ilegíveis.

## Fases

1. Conteúdo por perfil e licenças, mais as amostras para a revisão humana. *O código entrou
   em 2026-12-19* (detalhes abaixo).
2. Lista cifrada, rótulos com chave, perfil no `EMAIL_DESTINATARIOS` e várias mensagens por
   execução.
3. Inscrição por e-mail (`inscricoes.yml`), rodapé, `List-Unsubscribe` e teto.
4. Site no GitHub Pages e página de privacidade. *Adiantada: a homepage, com a seção de
   privacidade, entrou em 2026-12-19; até as fases 2 e 3, as inscrições que ela gera são
   incluídas à mão.*
5. Abertura gradual.

## Implementação da fase 1

- **A troca da MS pela BLIVRE** fica em `agente/exibicao.py`. A busca continua na MS, que tem
  os índices e o cânon de 73 livros. A troca vem depois da busca, versículo a versículo, pela
  referência canônica. `Repositorio.refs_eng` junta a ela as faixas do mapa de versificação e os
  versículos que a MS funde com o seguinte. Se falta um versículo na BLIVRE, a passagem inteira
  fica só com a referência: o texto não sai pela metade.
- **Fonte de citação (V3):** o texto que a mensagem não exibe ainda vai ao LLM, para ele
  entender a passagem, mas não vale como fonte de citação. O prompt pede para não citar entre
  aspas a passagem `so_referencia`, e o marcador dela vira só a referência.
- **Rodapé:** só atribui as traduções cujo texto aparece. A passagem só com referência não
  leva sigla de tradução.
- **Plano de leitura da semana:** compara as passagens pelas referências canônicas, que não
  mudam com a tradução. Pelos ids dos versículos, uma passagem da MS e a mesma na BLIVRE
  pareceriam diferentes.
- **Valores dos perfis:** os termos vetados, as instruções e o fecho da oração estão em
  `config/perfis.yaml` e passam pela revisão humana com as amostras.
