#include "dns.h"

#include <stdio.h>
#include <string.h>

/*================================================*/
/*=============== COMPARAR DNS ===================*/
/*================================================*/

void comparar_dns(
    char ips_encontrados[20][20][16],
    int total_ips_dns[20],
    char *dns_servers[],
    int total_dns
) {

    printf("\n");

    printf("==================================================\n");

    printf(" COMPARACAO ENTRE SERVIDORES DNS\n");

    printf("==================================================\n");

    /*
    Se o primeiro DNS nao retornou IP,
    nao existe referencia para comparar.
    */

    if (total_ips_dns[0] == 0) {

        printf(
            "[INFO] Nenhum IP valido encontrado "
            "para comparacao.\n"
        );

        printf("\n");

        return;
    }

    /*================================================*/
    /*============== IP DE REFERENCIA ================*/
    /*================================================*/

    char ip_referencia[16];

    strcpy(
        ip_referencia,
        ips_encontrados[0][0]
    );

    printf(
        "[INFO] IP de referencia: %s\n\n",
        ip_referencia
    );

    /*================================================*/
    /*============== COMPARAR SERVIDORES =============*/
    /*================================================*/

    for (int dns = 0; dns < total_dns; dns++) {

        int encontrou = 0;

        for (int ip = 0; ip < total_ips_dns[dns]; ip++) {

            if (
                strcmp(
                    ip_referencia,
                    ips_encontrados[dns][ip]
                ) == 0
            ) {

                encontrou = 1;
            }
        }

        /*--------- RESULTADO ---------*/

        if (encontrou) {

            printf(
                "[OK] %s respondeu corretamente.\n",

                dns_servers[dns]
            );
        }

        else {

            printf(
                "[ALERTA] %s retornou "
                "resultado diferente.\n",

                dns_servers[dns]
            );
        }
    }

    printf("\n");
}
/*
Se o servidor aplicar Redirecionamento (Ex: OpenDNS no site de vírus): O Google devolve o IP real 146.112.59.12. O OpenDNS devolve o IP de bloqueio 146.112.61.108. O strcmp vai ver que são diferentes, encontrou fica a 0 e o programa dispara um [ALERTA].

Se o servidor aplicar Filtro Familiar (Ex: CleanBrowsing no Reddit): O CleanBrowsing devolve NXDOMAIN (zero IPs). Como a lista dele está vazia, o laço nem roda, encontrou fica a 0 e o programa dispara um [ALERTA].

Se o servidor sofrer Bloqueio Judicial (Ex: Provedor Local no Polymarket): O provedor local sofre TIMEOUT devido ao bloqueio da Anatel e não guarda nenhum IP. O programa não encontra a referência e dispara um [ALERTA].
*/