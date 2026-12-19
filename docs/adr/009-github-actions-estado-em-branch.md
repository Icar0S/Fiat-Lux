# ADR-009: GitHub Actions + estado em branch

- **Status:** aceito (2026-11-09)

## Contexto

Execução agendada sem servidor próprio.

## Decisão

Cron diário (09:40 UTC = 06:40 Fortaleza, para o e-mail chegar por volta das 7h; era 05:00 até 12/11/2026) e semanal (sábado 20:00 UTC); `concurrency: fiat-lux`; `estado.sqlite` numa branch órfã `estado`; `biblia.sqlite` como asset de Release (`construir-indice.yml`); modelos do HF em `actions/cache`.

## Consequências

Requer criar a branch `estado` e os segredos; as actions devem ser fixadas por SHA antes de ir ao ar (§13.1). Alternativa B: VPS com systemd timer.

## Adendo (2026-12-19): o horário vem de fora

De 13/11 a 18/12/2026, as 35 execuções agendadas da diária começaram de 2 a 22 horas depois das
06:40 (34 delas, 6 horas ou mais; mediana de 9,5 h), e o agendamento de um dia sumiu. O job
começava segundos depois de o GitHub criar a execução: o atraso é do agendador do GitHub, que não
garante horário, e não do workflow. Nesse período, 01/12 e 14/12 ficaram sem mensagem (a
execução atrasada passou da meia-noite e gerou a do dia seguinte), e a semanal de 12/12, que
rodou no domingo, preparou a semana seguinte.

- A hora certa passa a vir de um disparo externo (`workflow_dispatch` pela API, com um token
  fine-grained só deste repositório e só `Actions: Read and write`): o `crontab` de uma máquina
  sempre ligada ou um serviço de cron pela web (guia, seção 10). O `schedule` do GitHub fica de
  reserva.
- A execução que chega com o dia (ou a semana) já entregue a todos termina antes de gerar, em
  segundos, sem usar o servidor de LLM nem sobrescrever `saidas/`.
- A semanal usa o sábado da semana ISO do dia em que roda: no domingo, o da véspera.
- A diária agendada que começa antes das 06:40 é a reserva de ontem (3 das 35 começaram assim):
  prepara ontem, se faltou, em vez de adiantar hoje para a madrugada. A conta fica no primeiro
  passo do workflow, para valer a hora em que a execução começou.
- As actions passaram para `actions/checkout@v7`, `astral-sh/setup-uv@v7` e `actions/cache@v6`
  (Node 24), e o Dependabot junta as próximas atualizações das actions num PR só. A fixação por
  SHA continua pendente.
