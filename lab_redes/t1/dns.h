#ifndef DNS_H
#define DNS_H

#include <stdint.h>

#define MAX_SERVERS 30  
#define MAX_IPS     20
#define IP_STR_LEN  16

struct dns_header {

    uint16_t query_id;
    uint16_t flags;
    uint16_t qdcount;
    uint16_t ancount;
    uint16_t nscount;
    uint16_t arcount;
};



void cria_header(struct dns_header *header);

int montar_query(
    unsigned char *buffer,
    char *domain
);

int enviar_query(
    unsigned char *buffer,
    int tamanho,
    char *dns_server,
    unsigned char *response
);

void analisar_resposta(
    unsigned char *response,
    int response_size,
    int dns_index
);

void comparar_dns(
    char ips_encontrados[20][20][16],
    int total_ips_dns[20],
    char *dns_servers[],
    int total_dns
);

void executar_benchmark_desempenho(char *dns_servers[], int total_dns);

#endif