#include "dns.h"

#include <arpa/inet.h>


void cria_header(struct dns_header *header) {
    header->query_id = htons(0x1234);  // ID da query
    header->flags    = htons(0x0100);  // query + recursion desired
    header->qdcount  = htons(1);       // 1 pergunta
    header->ancount  = htons(0);       // 0 respostas (query)
    header->nscount  = htons(0);       // 0 autoridade
    header->arcount  = htons(0);       // 0 adicional
}



