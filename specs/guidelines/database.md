# Banco relacional e SQLAlchemy

Quando Python acessar banco relacional, use SQLAlchemy e centralize a infraestrutura:

- um módulo cria `Engine` ou `AsyncEngine`; não crie engine por requisição ou consulta;
- configure URL por ambiente, `pool_pre_ping`, limites de `pool_size` e `max_overflow`, `pool_timeout` e
  `pool_recycle` conforme capacidade e comportamento do banco;
- uma fábrica cria sessões curtas (`sessionmaker` ou `async_sessionmaker`);
- caso de uso recebe unidade de trabalho ou porta, sem importar SQLAlchemy no domínio;
- contexto de requisição ou job abre sessão, confirma no sucesso, reverte na exceção e fecha em `finally` ou
  context manager; sessão nunca é global ou compartilhada entre tarefas concorrentes;
- consultas evitam N+1, paginação sem limite e transações longas;
- Alembic controla migrações; produção não cria esquema implicitamente;
- telemetria acompanha conexões em uso, espera do pool, duração de transação, timeout e falhas;
- testes comprovam commit, rollback, fechamento e comportamento quando o pool esgota.

Não misture APIs síncrona e assíncrona sem adaptador explícito. Credenciais não entram em código, log ou ADR.
