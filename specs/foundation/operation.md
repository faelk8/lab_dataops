# Funcionamento e operação

## Executar localmente

Comandos definitivos ainda não existem. Planejar instalação Poetry, geração com seed, execução SDP real, validação, `docker compose up --build`, inspeção de logs e `docker compose down`. Não publicar atalhos de README antes de testá-los.

## Configuração e segredos

Configuração tipada por CLI e variáveis com valores seguros; fixtures não exigem `.env`. Sem tokens ou endpoints externos. Futuras credenciais exigiriam `.env.example` sem segredo. IA externa desativada por padrão.

## Observabilidade

Logs locais correlacionam `run_id`, dataset, etapa e `event_id`; métricas têm fonte, unidade, timestamp e execução. Indicadores iniciais: recebidos/esperados, freshness, nulos, duplicatas, rejeições, latência de processamento e incidentes por severidade. Alertas não são enviados a terceiros; Prometheus/Grafana opcionais.

## Falhas e recuperação

Erro em geração, validação ou pipeline preserva a execução anterior e registra falha sem mascarar exceção. Replay usa `run_id` e chaves determinísticas; saída parcial não aparece como sucesso. Reset de dados será explícito e restrito ao diretório temporário do laboratório, com proteção contra caminhos fora dele. Sem recuperação de serviço remoto no MVP.

## Proteção do banco

SQLite single-user local. SQLAlchemy terá engine e pool centralizados, sessão curta por caso de uso, transação delimitada por escrita e context manager para fechamento. Não manter conexão aberta durante a vida do dashboard; timeout e migração serão definidos na implementação.

## Estado da operação

Executado: `docker info --format '{{.ServerVersion}}'` retornou `29.10.1`. SDP CLI ainda não inicia: falta `grpcio-status >= 1.48.1`. Nenhum container foi iniciado e nenhuma dependência foi instalada.
