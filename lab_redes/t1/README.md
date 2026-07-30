# Scanner DNS Multisservidor sobre UDP

Este projeto consiste em uma ferramenta de análise de resolução DNS desenvolvida em C para a disciplina de Laboratório de Redes de Computadores da PUCRS. O programa realiza consultas manuais em formato binário seguindo a RFC 1035 sobre o protocolo de transporte UDP na porta 53, inspecionando políticas de filtragem, detecção de censura/bloqueios e mensurando o desempenho de múltiplos servidores.

##  Estrutura de Arquivos do Projeto

* **`main.c`**: Ponto de entrada do programa. Contém o laço principal que percorre a lista de 19 servidores lógicos e os 9 domínios de teste, além de disparar a rotina de avaliação de desempenho.
* **`dns.h`**: Cabeçalho global com as definições de estruturas binárias do protocolo (Header, Question, Resource Record) e protótipos das funções.
* **`dns_query.c`**: Responsável pela montagem manual do pacote binário de consulta (Query) e configuração de socket com timeout de 2 segundos.
* **`dns_response.c`**: Executa o parsing dos bytes recebidos no buffer de resposta, extraindo o código de erro (RCODE) e os endereços IPv4 dos registros do Tipo A.
* **`dns_compare.c`**: Realiza a análise comparativa entre as respostas dos servidores para apontar divergências e possíveis redirecionamentos ou bloqueios.
* **`Makefile`**: Script de automação para compilação e execução simplificada do projeto no terminal Linux.
* **`dados_dns.csv`**: Arquivo com os dados brutos consolidados extraídos da execução do scanner.

---

## 🚀 Como Compilar e Rodar o Código

A ferramenta foi projetada para ambientes Linux e utiliza o compilador GCC. 

 **Para compilar o projeto:**
   ```bash
   make clean
   make
   make run
```
# Guia de Interpretação do Arquivo `resultado.log`

Este guia orienta como analisar e explicar cada seção do arquivo de log gerado pelo Scanner DNS multisservidor.

---

## 1. Bloco de Consulta Individual (Query e Resposta)

Sempre que o programa consulta um servidor para um domínio, ele gera um bloco detalhado. A interpretação de cada campo deve ser feita da seguinte forma:

* **`PACOTE DNS MONTADO` / `Tamanho da query`**: Comprova que o programa calculou e reservou em memória o número exato de bytes exigido pela RFC 1035 para codificar o nome do domínio em formato binário. O tamanho varia conforme o comprimento do nome do site.
* **`HEX DA QUERY`**: Representa o dump hexadecimal do **pacote real enviado para a rede**. 
    * Os dois primeiros bytes (`12 34`) correspondem ao *Transaction ID* definido manualmente no código.
    * Os dois bytes seguintes (`01 00`) são as flags operacionais que definem o pacote como uma consulta padrão (Standard Query).
    * O restante dos bytes são os caracteres do domínio e os campos `QTYPE` e `QCLASS`.
* **`RESPOSTA DNS RECEBIDA` / `Tempo`**: Exprime a latência da viagem de ida e volta (RTT - *Round-Trip Time*) medida em milissegundos. É o tempo decorrido desde o envio do pacote UDP na porta 53 até o retorno dos dados ao socket.
* **`HEX DA RESPOSTA`**: Apresenta o fluxo bruto de bytes devolvido pelo servidor remoto. O parser valida a integridade do pacote checando se os dois primeiros bytes combinam com o ID da query (`12 34`).
* **`RCODE`**: Código de status de erro retornado no cabeçalho DNS:
    * **`RCODE : 0`**: Indica **Sucesso**. O domínio foi encontrado e resolvido.
    * **`RCODE : 3`**: Indica **NXDOMAIN** (Domain Name Error). O servidor respondeu de forma explícita que o domínio não existe na internet.
* **`ENDEREÇOS IPv4 ENCONTRADOS`**: Resultado final do algoritmo de parsing do grupo. Mostra que o código varreu os bytes da resposta, localizou os registros do Tipo A (`0x0001`) e traduziu os 4 bytes binários finais de cada registro para o formato IP legível por humanos (X.X.X.X).

---

## 2. Mensagens de Alerta de Divergência (`[ALERTA]`)

Abaixo dos testes de cada domínio, a rotina de comparação emite alertas automáticos que evidenciam o comportamento de segurança e censura dos servidores:

* **Bloqueio por Redirecionamento (Ex: OpenDNS em `internetbadguys.com`):** O programa gera um alerta informando que o IP retornado divergiu do consenso (IP de referência). Isso prova que o filtro interceptou a consulta e substituiu o IP real por um IP próprio, com o objetivo de desviar o tráfego do usuário para uma página web de aviso de segurança.
* **Bloqueio Familiar (Ex: CleanBrowsing em `reddit.com`):** O log acusa uma divergência baseada em `RCODE : 3`. Isso prova que a blacklist do provedor familiar simulou artificialmente a inexistência da rede social para impedir o estabelecimento da conexão.
* **Bloqueio Judicial / Omissão (Ex: Provedor Local em `polymarket.com`):** O servidor do ISP local gera uma falha por esgotamento de tempo (Timeout). Isso demonstra de forma prática a técnica de descarte silencioso de pacotes (*packet dropping*) utilizada por firewalls de operadoras brasileiras para cumprir determinações judiciais da Anatel, fazendo a aplicação desistir após esperar por 2 segundos.

---

## 3. Tabela de Ranking Final de Desempenho (Benchmark)

Posicionada no encerramento do log, ela resume o comportamento de estabilidade e a velocidade da malha de servidores testados:

* **`Min (ms)` e `Max (ms)`**: Indicam os limites de oscilação e a estabilidade da rota UDP. Uma distância curta entre o mínimo e o máximo aponta para um link estável, enquanto variações bruscas evidenciam saturação ou reencaminhamento de rotas.
* **`Media (ms)`**: É o parâmetro central de ordenação. O algoritmo de **Bubble Sort** classifica os servidores do menor tempo para o maior. Os servidores posicionados no topo (como Quad9 e Cloudflare operando na casa de 14ms) comprovam a eficácia das redes de distribuição Anycast, cujos servidores físicos estão instalados localmente próximos à rede do usuário.
* **`Perdas`**: Mede a confiabilidade e a presença de bloqueios na infraestrutura. Servidores com conectividade plena operam em `0 / 10`. Servidores sob censura ou fora de operação registram `10 / 10` (100% de perda), evidenciando o acionamento do timeout em todas as tentativas de conexão consecutivas.