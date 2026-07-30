# Multiplicador Sequencial com UVM e DPI-C

Projeto de verificação em SystemVerilog para um **multiplicador sequencial de 16x16 bits**, utilizando **UVM** e integração com **DPI-C** para geração de estímulos e modelo de referência.

---

## Visão Geral

O projeto implementa um ambiente de verificação completo para um DUT sequencial, com comparação automática entre o resultado do hardware e um modelo em C.

### Fluxo de Verificação

O fluxo de verificação segue a arquitetura padrão UVM:

Transaction → Sequence → Driver → Interface → DUT → Monitor → Scoreboard → Modelo de Referência (DPI-C) → Comparação

- A **sequence** gera os estímulos via DPI-C  
- O **driver** aplica os dados ao DUT respeitando o handshake  
- O **monitor** captura entradas e saídas  
- O **scoreboard** compara com o modelo em C

No scoreboard, cada transação monitorada é comparada com o resultado esperado gerado pela função em C via DPI-C. 

Se os valores coincidirem, é emitida a mensagem `SCBD_MATCH`; caso contrário, `SCBD_MISMATCH`.

## Arquitetura do Sistema

### Multiplicador Sequencial

O DUT é um multiplicador sequencial implementado em `rtl/multiplier.sv`.

- Entradas: `in1`, `in2`, `start`, `clk`, `reset`
- Saídas: `out` (32 bits), `done`

Características:

- Operação leva múltiplos ciclos (**~17 ciclos de clock para 16 bits**)
- Implementação baseada em:
  - Registradores de deslocamento
  - Acumulador
  - Máquina de estados (FSM)

Estados da FSM:

- `IDLE`: aguarda início
- `RUN`: executa multiplicação
- `DONE`: resultado disponível

---

### Controle de Handshake

O wrapper `rtl/multiplier_top.sv` implementa controle de fluxo entre UVM e DUT:

- `valid_ip` → inicia operação (`start`)
- `ready_op` → indica que o DUT pode receber novos dados
- `valid_op` → indica que a saída é válida (`done`)

Isso evita sobreposição de transações no ambiente UVM.

---

### Mapeamento de Sinais

| Interface UVM | DUT |
|--------------|-----|
| `data_ip_1`  | `in1` |
| `data_ip_2`  | `in2` |
| `valid_ip`   | `start` |
| `data_op`    | `out` |
| `valid_op`   | `done` |
| `clk`        | `clk` |
| `rst`        | `reset` |

---

## Ambiente UVM

Estrutura localizada em `verif/`:

- `top_tb.sv`: top-level da simulação
- `multiplier_pkg.sv`: pacote UVM
- `multiplier_if.sv`: interface
- `objects/`: transações e sequences
- `components/`: driver, monitor, scoreboard, env, test

### Agentes

- `m_agt_in`: ativo (driver + sequencer)
- `m_agt_out`: passivo (monitor)

---

## Integração DPI-C

A integração com C tem dois papéis principais:

### 1. Geração de Estímulos

A sequence (`multiplier_seq.sv`) consome vetores definidos em C:

- `reset_vectors()`: reinicia a sequência
- `next_vector(...)`: retorna novos operandos

### 2. Estrutura do projeto
### Estrutura do Projeto

```text
Makefile
run.do

dpi/
  common.c

rtl/
  multiplier.sv
  multiplier_top.sv

verif/
  multiplier_if.sv
  multiplier_pkg.sv
  top_tb.sv
  components/
  objects/
  headers/

work/
```
### 3. Modelo de Referência

O scoreboard chama a função em C:

```c
int multiplier(int a, int b);
```
## Como Executar

O projeto utiliza um `Makefile` para automatizar todas as etapas de compilação e simulação.

1. Compilar a biblioteca DPI-C:

   make dpi

2. Executar a simulação em modo batch (terminal):

   make sim

3. Executar a simulação com interface gráfica (Questa/ModelSim):

   make sim-gui

4. Limpar arquivos gerados:

   make clean

## Casos de Teste Executados

Os testes aplicados ao DUT são fornecidos por uma tabela de vetores no código C (`dpi/common.c`) e cobrem diferentes cenários relevantes para validação do multiplicador.

Abaixo estão exemplos representativos dos casos testados:

| Caso | Entrada A | Entrada B | Resultado Esperado (hex) | Descrição |
|-----:|----------:|----------:|--------------------------|-----------|
| 1 | 0x0000 | 0x0000 | 0x00000000 | Multiplicação por zero |
| 2 | 0x0000 | 0x0019 | 0x00000000 | Zero × valor |
| 3 | 0x0001 | 0x0063 | 0x00000063 | Elemento neutro |
| 4 | 0x000F | 0x000F | 0x000000E1 | Valores pequenos |
| 5 | 0x0010 | 0x0010 | 0x00000100 | Potência de 2 |
| 6 | 0x0080 | 0x0002 | 0x00000100 | Transição de bit significativo |
| 7 | 0x00FF | 0x0001 | 0x000000FF | Valor máximo × 1 |
| 8 | 0x00FF | 0x00FF | 0x0000FE01 | Máximo × máximo |

Além desses, o conjunto completo inclui **38 vetores**, cobrindo:

- Valores zero
- Elemento neutro (multiplicação por 1)
- Potências de 2
- Valores máximos
- Casos aleatórios
- Combinações com overflow de 16 bits

Todos os testes foram validados com sucesso pelo scoreboard:

- `SCBD_MATCH`: 38 
- `SCBD_MISMATCH`: 0 

Isso confirma que o comportamento do DUT está consistente com o modelo de referência em C. 

## Resultado da Simulação

A simulação foi executada utilizando o fluxo automatizado:

make clean 
make dpi 
make sim 

Durante a execução, o ambiente UVM inicializa corretamente e executa o teste `multiplier_test`, aplicando os vetores de entrada e comparando os resultados com o modelo de referência em C via DPI-C.

### Saída do Scoreboard

Abaixo estão trechos representativos da execução:

UVM_INFO [SCBD_MATCH] Sucesso! Exp:0 Obtido:0
UVM_INFO [SCBD_MATCH] Sucesso! Exp:ffff Obtido:ffff
UVM_INFO [SCBD_MATCH] Sucesso! Exp:fffe0001 Obtido:fffe0001
UVM_INFO [SCBD_MATCH] Sucesso! Exp:40000000 Obtido:40000000

Cada mensagem indica que o valor produzido pelo DUT corresponde exatamente ao valor esperado calculado pelo modelo em C.

### Resumo da Execução

SCBD_MATCH     : 38
SCBD_MISMATCH  : 0
UVM_ERROR      : 0
UVM_FATAL      : 0

Tempo total de simulação: ~3232 ns

### Conclusão

Todos os vetores de teste foram executados com sucesso, sem divergências entre o DUT e o modelo de referência.

Isso confirma que:

- A implementação do multiplicador sequencial está correta
- A integração com DPI-C está funcionando adequadamente
- O ambiente UVM está validando corretamente o comportamento do DUT
