#include "dns.h"

#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <arpa/inet.h>
#include <sys/socket.h>
#include <time.h>
#include <sys/time.h>


#define PORT 53


/*================ MONTAR QUERY ==================*/


int montar_query(
    unsigned char *buffer,
    char *domain_input
) {

    struct dns_header header;

    memset(buffer, 0, 512);

    /*--------- HEADER DNS ---------*/

    cria_header(&header);

    memcpy(buffer, &header, sizeof(header));

    /*--------- DOMINIO ---------*/

    int pos = sizeof(header);

    char domain[256];

    strcpy(domain, domain_input);

    char *token = strtok(domain, ".");

    while (token != NULL) {

        int len = strlen(token);

        /* tamanho da label */
        buffer[pos++] = len;

        /* caracteres */
        for (int i = 0; i < len; i++) {

            buffer[pos++] = token[i];
        }

        token = strtok(NULL, ".");
    }

    /* fim do dominio */
    buffer[pos++] = 0x00;

    /*--------- QTYPE ---------*/

    /* TYPE A */
    buffer[pos++] = 0x00;
    buffer[pos++] = 0x01;

    /*--------- QCLASS ---------*/

    /* IN */
    buffer[pos++] = 0x00;
    buffer[pos++] = 0x01;

    
    /*================ DEBUG QUERY ===================*/
    

    printf("------------------------------------\n");
    printf("PACOTE DNS MONTADO\n");
    printf("------------------------------------\n");

    printf("Dominio consultado : %s\n", domain_input);

    printf("Tamanho da query   : %d bytes\n", pos);

    printf("\nHEX DA QUERY:\n\n");

    for (int i = 0; i < pos; i++) {

        printf("%02x ", buffer[i]);

        /* quebra linha a cada 16 bytes */
        if ((i + 1) % 16 == 0) {

            printf("\n");
        }
    }

    printf("\n\n");

    return pos;
}


/*================ ENVIAR QUERY ==================*/


int enviar_query(
    unsigned char *buffer,
    int tamanho,
    char *dns_server,
    unsigned char *response
) {

    int sock;

    struct sockaddr_in server_addr;

    sock = socket(AF_INET, SOCK_DGRAM, 0);

    if (sock < 0) {

        perror("Opening socket");

        return -1;
    }

    /*--------- CONFIGURAR TIMEOUT ---------*/
    /* Evita que o programa trave se o DNS nao responder */
    struct timeval tv;
    tv.tv_sec = 2; 
    tv.tv_usec = 0;
    if (setsockopt(sock, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv)) < 0) {
        perror("Error setting timeout");
    }

    memset(&server_addr, 0, sizeof(server_addr));

    server_addr.sin_family = AF_INET;

    server_addr.sin_port = htons(PORT);

    /*--------- CONVERTER IP ---------*/

    if (
        inet_pton(
            AF_INET,
            dns_server,
            &server_addr.sin_addr
        ) <= 0
    ) {

        perror("Invalid address");

        close(sock);

        return -1;
    }

    
    /*=============== MEDIR TEMPO ====================*/
    

    struct timeval inicio, fim;

    gettimeofday(&inicio, NULL);    
    
    /*================ ENVIANDO QUERY ================*/
    

    printf("------------------------------------\n");
    printf("ENVIANDO CONSULTA DNS\n");
    printf("------------------------------------\n");

    printf("Servidor DNS : %s\n", dns_server);

    if (
        sendto(
            sock,
            buffer,
            tamanho,
            0,
            (const struct sockaddr *)&server_addr,
            sizeof(server_addr)
        ) == -1
    ) {

        perror("sendto");

        close(sock);

        return -1;
    }

    printf("Status       : QUERY ENVIADA\n");

    
    /*=============== RECEBER RESPOSTA ===============*/
    

    int response_size = recvfrom(
        sock,
        response,
        512,
        0,
        NULL,
        NULL
    );
    /*tecnica de censura*/
    gettimeofday(&fim, NULL);

    if (response_size < 0) {

        perror("recvfrom");

        close(sock);

        return -1;
    }

    
    /*=============== CALCULAR TEMPO =================*/
    

   double tempo_ms =
    (fim.tv_sec - inicio.tv_sec) * 1000.0;

    tempo_ms +=
    (fim.tv_usec - inicio.tv_usec) / 1000.0;

    
    /*=============== MOSTRAR RESPOSTA ===============*/
    

    printf("\n------------------------------------\n");
    printf("RESPOSTA DNS RECEBIDA\n");
    printf("------------------------------------\n");

    printf("Servidor DNS : %s\n", dns_server);

    printf("Tamanho      : %d bytes\n", response_size);

    printf("Tempo        : %.2f ms\n", tempo_ms);

    printf("\nHEX DA RESPOSTA:\n\n");

    for (int i = 0; i < response_size; i++) {

        printf("%02x ", response[i]);

        /* quebra linha a cada 16 bytes */
        if ((i + 1) % 16 == 0) {

            printf("\n");
        }
    }

    printf("\n\n");

    close(sock);

    return response_size;
}