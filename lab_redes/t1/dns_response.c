#include "dns.h"

#include <stdio.h>
#include <string.h>

/*
Essas variaveis foram definidas no main.c
Usamos extern para acessa-las aqui.
*/

extern char ips_encontrados[25][20][16];

extern int total_ips_dns[25];


/*============== ANALISAR RESPOSTA ===============*/


void analisar_resposta(
    unsigned char *response,
    int response_size,
    int dns_index
) {

    
    /*================ ANALISE RCODE =================*/
    

    unsigned char rcode = response[3] & 0x0F;

    printf("------------------------------------\n");
    printf("ANALISE DA RESPOSTA DNS\n");
    printf("------------------------------------\n");

    printf("RCODE : %d\n", rcode);

    /*--------- STATUS DNS ---------*/

    if (rcode == 0) {

        printf("STATUS : CONSULTA REALIZADA COM SUCESSO\n");
    }

    else if (rcode == 3) {

        printf("STATUS : NXDOMAIN\n");

        printf(
            "INFO   : Dominio nao existe.\n"
        );
    }

    else if (rcode == 5) {

        printf("STATUS : REFUSED\n");

        printf(
            "INFO   : Servidor recusou a consulta.\n"
        );
    }

    else {

        printf("STATUS : ERRO DNS DESCONHECIDO\n");
    }

    printf("\n");

    
    /*================ EXTRAIR IPS ===================*/
    

    int total_ips = 0;

    printf("------------------------------------\n");
    printf("ENDERECOS IPv4 ENCONTRADOS\n");
    printf("------------------------------------\n");

    /* Procura pela assinatura estrutural do registro Tipo A:
    c0 0c (ponteiro) + 00 01 (tipo A) + 00 01 (classe IN)
    Isso evita ler lixo ou metadados de TTL como se fossem IPs
    */
    for (int i = 0; i < response_size - 12; i++) {

        if (
            response[i] == 0xc0 && 
            response[i + 1] == 0x0c &&
            response[i + 2] == 0x00 && 
            response[i + 3] == 0x01 &&
            response[i + 4] == 0x00 &&
            response[i + 5] == 0x01
        ) {
            
            /* O IP comeca exatamente 12 bytes apos o inicio da assinatura */
            int idx_ip = i + 12;
            
            /* Garante que os 4 bytes do IP estao dentro do pacote */
            if (idx_ip + 3 >= response_size) {
                continue;
            }

            int ip1 = response[idx_ip];
            int ip2 = response[idx_ip + 1];
            int ip3 = response[idx_ip + 2];
            int ip4 = response[idx_ip + 3];

            total_ips++;

            printf(
                "[%d] %d.%d.%d.%d\n",
                total_ips,
                ip1,
                ip2,
                ip3,
                ip4
            );

            
            /*================ SALVAR IP =====================*/
            

            sprintf(
                ips_encontrados[dns_index]
                               [total_ips_dns[dns_index]],

                "%d.%d.%d.%d",

                ip1,
                ip2,
                ip3,
                ip4
            );

            total_ips_dns[dns_index]++;

            
            /*============ DETECCAO IPS SUSPEITOS ============*/
            

            /*--------- 0.0.0.0 ---------*/

            if (
                ip1 == 0 &&
                ip2 == 0 &&
                ip3 == 0 &&
                ip4 == 0
            ) {

                printf(
                    "  [ALERTA] Endereco nulo detectado "
                    "(0.0.0.0)\n"
                );
            }

            /*--------- LOCALHOST ---------*/

            if (
                ip1 == 127 &&
                ip2 == 0 &&
                ip3 == 0 &&
                ip4 == 1
            ) {

                printf(
                    "  [ALERTA] Localhost detectado "
                    "(127.0.0.1)\n"
                );
            }
            
            /* Pula o registro processado para evitar releitura */
            i += 15; 
        }
    }

    
    /*=============== NENHUM IP ======================*/
    

    if (total_ips == 0) {

        printf(
            "Nenhum endereco IPv4 encontrado.\n"
        );
    }

    printf("\n");
}