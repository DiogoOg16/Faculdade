# Nome do executavel final
TARGET = main

# Lista de todos os arquivos fontes em C
SRCS = main.c dns.c dns_query.c dns_response.c dns_compare.c

# Comando padrão: Compila o projeto
all: $(TARGET)

$(TARGET): $(SRCS)
	gcc $(SRCS) -o $(TARGET)

# Compila e roda o scanner, reescrevendo o arquivo resultado.log
run: $(TARGET)
	./$(TARGET) > resultado.log

# Limpa o executavel gerado
clean:
	rm -f $(TARGET)