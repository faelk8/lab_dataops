# Roteiro de demonstração de 30–60 segundos

**Status: RASCUNHO.** Não há vídeo, GIF ou screenshot fabricado como evidência.

1. 0–10 s: mostrar `experiment` e explicar dados sintéticos/relógio controlado.
2. 10–25 s: abrir painel, filtrar orders e ler evidência de schema/nulidade.
3. 25–40 s: reconhecer o incidente e mostrar a trilha de auditoria.
4. 40–50 s: repetir o lote e destacar skipped_batches, sem duplicação.
5. 50–60 s: abrir métricas Gold e explicar um limite: matriz binária não mede RCA.

Capture somente depois de executar os comandos com banco correto. Não mostrar
credenciais, arquivos pessoais ou caminhos privados que não sejam necessários.
Uma demo ao vivo depende de Java/Docker e recursos disponíveis; prepare o lote
antes de iniciar a gravação se o objetivo for mostrar a interface.

## Carrossel de cinco slides — roteiro

1. Job verde e contrato inválido: problema e dados sintéticos.
2. Gerador e rótulos separados: desenho do experimento.
3. Bronze/Silver/Gold: quarentena explícita no Spark open source.
4. Incidente e replay: evidência imutável e anotação humana.
5. O que os números provam: matriz binária, limites e próximos estudos.

Link real do repositório: <https://github.com/faelk8/lab_dataops>. A disponibilidade
pública/privada e as branches devem ser verificadas manualmente antes de publicar.
