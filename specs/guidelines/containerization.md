# Containerização com Docker

- Use Dockerfile reproduzível, versões fixadas, estágios separados quando úteis e usuário não privilegiado.
- Mantenha imagem mínima sem ferramentas, caches, fontes ou segredos desnecessários.
- Use `.dockerignore`; configuração entra por ambiente ou segredo, nunca embutida na imagem.
- Defina healthcheck, sinais, encerramento gracioso e limites de recursos proporcionais ao serviço.
- Docker Compose registra serviços, redes, volumes, dependências saudáveis e perfis de desenvolvimento/teste.
- Banco e filas usam volumes nomeados; testes usam recursos isolados e descartáveis.
- Os mesmos comandos documentados precisam construir, iniciar, validar e encerrar o ambiente.

Plano do projeto: `docker compose build`, `docker compose up -d`, `docker compose ps`, logs do serviço, smoke de geração/consulta local e `docker compose down`. Nenhum serviço Compose foi implementado ou iniciado nesta fase. Healthcheck deve confirmar que a aplicação responde localmente; build, CPU/memória e desligamento gracioso serão validados antes de publicar instruções.
