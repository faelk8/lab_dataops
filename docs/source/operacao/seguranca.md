# Segurança e limites de uso

O projeto usa apenas fixtures sintéticas, não baixa dados privados e não envia
métricas a provedores de IA. O dashboard tem telemetria Streamlit desativada pela
CLI e bind local por padrão. O Compose de processamento não possui rede externa.

O sanitizer mascara padrões comuns, não todos os dados pessoais possíveis. Raw
JSON da quarentena deve permanecer sintético. SQLite é um arquivo local sem
criptografia/autorização de aplicação; permissões e backup são responsabilidade
do operador. Anotações possuem trilha na aplicação, não imutabilidade forense.

Preserve todas as regras do `.gitignore`. Não versione bancos, manifests, inputs
ou outputs de `data/`, nem use `git add -f`. A retirada do índice preserva arquivos
locais e não remove cópias históricas de commits anteriores.

## Escopo ainda não entregue

- LLM opcional, consentimento de envio, defesa de prompt injection e resumos de IA.
- Kafka/streaming, catálogo gerenciado, alta disponibilidade e concorrência distribuída.
- Integridade referencial completa entre os três domínios.
- Métricas de MTTA/MTTR, anotações de deploy, custo financeiro e SLO contínuo.
- Controle de acesso multiusuário, alertas externos e retenção automatizada.
- Classificação validada do tipo de incidente; a matriz atual só mede detecção binária.

Esses itens são limites/evoluções, não promessas de funcionalidades prontas.
