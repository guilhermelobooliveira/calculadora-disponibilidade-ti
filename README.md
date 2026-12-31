# Calculadora de disponibilidade de TI

CLI Python offline para calcular disponibilidade de um serviço em uma janela definida, a partir de intervalos de indisponibilidade. Projeto de portfólio pessoal de estudo, criado com apoio de IA. Todos os nomes, datas e eventos do exemplo são fictícios. Não é ferramenta corporativa, sistema oficial ou monitoramento de produção.

## Requisitos e execução

Python 3.9+ (biblioteca padrão; sem instalar dependências). Na raiz do projeto:

```bash
python calculadora_disponibilidade.py exemplo.json
python calculadora_disponibilidade.py exemplo.json --json
python -m unittest discover -s tests -v
```

O exemplo contém eventos sobrepostos e que ultrapassam os limites da janela. A saída calcula a indisponibilidade unificada como 20 minutos em 60, disponibilidade de aproximadamente 66,66667% e SLO de 99% não atingido.

## Formato e regras

JSON com `service`, `window.start`, `window.end`, `downtimes` (lista de objetos `start`/`end`) e, opcionalmente, `slo_percent` de 0 a 100. Datas devem ser ISO 8601 com deslocamento explícito (`Z`, `-03:00` etc.). Instantes são normalizados para UTC para comparar; os offsets equivalentes representam o mesmo instante.

- A janela e cada intervalo devem ter fim estritamente posterior ao início.
- Indisponibilidades são recortadas à janela; trechos fora dela não contam.
- Intervalos sobrepostos ou encostados são unidos antes da soma, evitando dupla contagem.
- Disponibilidade = (duração da janela − indisponibilidade unificada) / duração da janela × 100.
- O SLO é atingido quando a disponibilidade calculada é maior ou igual ao limite informado.
- JSON inválido, campo ausente, fuso ausente ou intervalo inválido resulta em erro e código de saída 2.

## Limites

Cálculo didático sobre segundos, sem calendários comerciais, feriados, manutenção planejada, ponderação por serviço, amostragem, dedução de dados, métricas de monitoramento ou definições contratuais de SLO. Não valida a veracidade dos registros. Arredondamento é apenas de apresentação; o JSON preserva a precisão numérica do cálculo. Não conecta, consulta nem altera sistemas.
