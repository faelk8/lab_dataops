# SQLite, incidentes e ações humanas

O adapter de incidentes usa SQLAlchemy com engine centralizada por processo,
pool limitado a duas conexões, overflow zero, timeout de cinco segundos e sessões
curtas. O contexto da sessão confirma ou desfaz a transação e sempre fecha a
conexão. SQLite habilita chaves estrangeiras. Alembic aplica a migração
`0001_incident_store` explicitamente.

`experiment` inicializa automaticamente o banco; para uso independente:

```bash
poetry run dataops-ai incidents init --database data/demo.sqlite3
```

## Modelo lógico

- `quality_runs`: snapshot por run/dataset, estado, métricas e motivos unknown.
- `incidents`: regra/severidade, observado/esperado, evidências, first_seen,
  last_seen e estado operacional.
- `incident_annotations`: ação, responsável, nota e instante da intervenção.

O ID de incidente é SHA-256 de run/dataset/regra; existe também restrição única.
Replay atualiza last_seen e snapshot, preservando o observado/esperado/evidência
do primeiro incidente. Não aumenta contagens cegamente entre execuções.

Estados operacionais `open`, `acknowledged` e `resolved` são separados dos estados
de qualidade. `false_positive` é marcação humana, não inferência automática. A
trilha de anotações é append-only pela aplicação; isso não é proteção contra um
administrador que edite diretamente o arquivo SQLite.

## Sanitização e acesso

O repositório mascara padrões comuns de segredos, bearer tokens e e-mails em
textos/evidências/razões unknown. Isso é defesa limitada por padrões, não DLP
universal. A quarentena Parquet preserva raw JSON sintético e não usa o mesmo
sanitizer. Nunca envie dados privados ao laboratório supondo anonimização completa.

O painel não tem autenticação/controle multiusuário de produção. Use loopback e
permissões locais do sistema. Não há envio a LLM/provedor externo; estatísticas
Streamlit são desativadas pela CLI.
