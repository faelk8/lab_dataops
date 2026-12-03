# Padronização e tipagem de dados

- Defina um modelo canônico por conceito; não replique enums, constantes ou regras entre camadas.
- Tipos são explícitos em parâmetros, retornos, coleções e valores opcionais. Evite `Any` sem justificativa.
- Valide entradas nas fronteiras e converta para tipos do domínio antes dos casos de uso.
- Registre nulabilidade, formato, unidade, faixa, precisão, timezone, codificação e semântica.
- Datas e horários têm timezone explícito, preferencialmente UTC internamente.
- Valores monetários usam decimal e moeda; não use ponto flutuante binário para regra financeira.
- IDs, enums e estados têm formatos estáveis; serialização e desserialização são testadas.
- Schemas, eventos e APIs possuem versão e política de compatibilidade.
- Dados inválidos falham de forma previsível ou seguem quarentena documentada; não são corrigidos silenciosamente.
- Testes cobrem limites, nulos, valores desconhecidos, compatibilidade e round-trip.
