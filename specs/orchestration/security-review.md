# Revisão de segurança da Pull Request

O agente `pr-review` assume também o papel de revisão de código da skill `seguranca`, no mesmo contexto
isolado. Quando a skill estiver disponível, leia seu `SKILL.md`, `references/metodologia.md` e
`subagentes/revisao-codigo.md`. Este roteiro preserva a cobertura passiva essencial em projetos onde a skill
separada não estiver instalada. Registre no parecer qual fonte foi usada.

## Escopo passivo

1. Inventarie entradas, saídas, dados sensíveis, fronteiras de confiança e operações privilegiadas afetadas
   pelo diff. Siga chamadas até o código que aplica os controles; não se limite às linhas alteradas.
2. Confira validação e codificação de entradas, queries, comandos, caminhos de arquivo, URLs, templates e
   desserialização contra injeção, traversal, SSRF e execução inesperada quando esses riscos existirem.
3. Confira autenticação, autorização por objeto e função, gestão de sessão, privilégios e isolamento de dados.
4. Procure segredos e dados pessoais no código, configuração, logs, erros, testes e artefatos. Não copie
   valores sensíveis para o relatório.
5. Revise dependências, permissões, configuração, CI/CD, containers, timeouts, limites, concorrência,
   transações, limpeza de recursos e comportamento em falhas de acordo com o escopo.
6. Execute verificações locais existentes, análise estática e testes negativos seguros quando aplicáveis.
   Não faça testes ativos de rede, fuzzing, carga ou exploração sem escopo, alvo e autorização explícitos.

Para cada problema, confirme o comportamento, localize arquivo e linha, descreva precondições, impacto,
evidência sanitizada, correção e teste de regressão. Registre áreas cobertas, checks impedidos e risco residual.
Ausência de achados não prova ausência de vulnerabilidades. Entregue tudo no relatório temporário da PR;
o revisor não altera a árvore nem inicia uma auditoria completa separada.
