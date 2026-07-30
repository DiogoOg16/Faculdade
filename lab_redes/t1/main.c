
#include "dns.h"

#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <sys/time.h>


/*=============== DNS SERVERS ====================*/


char *dns_servers[] = {
    /* --- SEM FILTRAGEM  --- */
    "8.8.8.8",         /* Google Public DNS */
    "8.8.4.4",         /* Google Public DNS Secundario */
    "1.1.1.1",         /* Cloudflare */
    "1.0.0.1",         /* Cloudflare Secundario */
    "9.9.9.10",        /* Quad9  */
    "64.6.64.6",       /* Verisign */

    /* --- FILTRO DE SEGURANCA --- */
    "9.9.9.9",         /* Quad9 */
    "208.67.222.222",  /* OpenDNS */
    "185.228.168.9",   /* CleanBrowsing Security */
    "94.140.14.14",    /* AdGuard DNS */

    /* --- FILTRO FAMILIAR --- */
    "1.1.1.3",         /* Cloudflare Family */
    "208.67.222.123",  /* OpenDNS FamilyShield */
    "185.228.168.168", /* CleanBrowsing Family */
    "94.140.14.15",    /* AdGuard Family */

    /* --- 5 SERVIDORES ADICIONAIS --- */
    "76.76.2.0",       /* Control D */
    "8.26.56.26",      /* Comodo Secure DNS */
    "200.225.197.34",  /* DNS Alternativo / Provedor Local */
    "4.2.2.1",         /* Level3 Public DNS */
    "1.1.1.2"          /* Cloudflare Security (Apenas Malware) */
};

int total_dns = 19; 


/*=============== DOMINIOS TESTE =================*/


char *domains[] = {
    "www.example.com",              /* Controle (Livre) */
    "www.pucrs.br",                 /* Controle Regional */
    "internetbadguys.com",          /* Teste OpenDNS (Bloqueio Seguranca) */
    "reddit.com",                   /* Rede Social (Bloqueio Familiar) */
    "tinder.com",                   /* Encontros (Bloqueio Familiar) */
    "polymarket.com",               /* Bloqueio Judicial Anatel */

    "www.github.com",               /* Adicional 1 - Controle extra */
    "www.openai.com",               /* Adicional 2 - Controle extra */
    "badsite.com"                   /* Adicional 3 - Simulacao generica */
};

int total_domains = 9;


/*============== ARMAZENAR IPS ===================*/

//max servers, max ips, ip size
char ips_encontrados[25][20][16];

int total_ips_dns[25];

/*==================== MAIN ======================*/


int main() {

    
    /*============== LOOP DOMINIOS ===================*/
    

    for (int d = 0; d < total_domains; d++) {

        printf("\n\n");
        printf("############################################\n");
        printf("TESTANDO DOMINIO: %s\n", domains[d]);
        printf("############################################\n");

        /* limpa arrays para novo dominio */
        memset(ips_encontrados, 0, sizeof(ips_encontrados));
        memset(total_ips_dns, 0, sizeof(total_ips_dns));

        
        /*=============== LOOP DNS =======================*/
        

        for (int dns = 0; dns < total_dns; dns++) {

            printf("\n====================================\n");
            printf("Consultando DNS: %s\n", dns_servers[dns]);
            printf("====================================\n");

            unsigned char buffer[512];
            unsigned char response[512];

            /*--------- MONTAR QUERY ---------*/
            int tamanho = montar_query(buffer, domains[d]);

            /*--------- ENVIAR QUERY ---------*/
            int response_size = enviar_query(buffer, tamanho, dns_servers[dns], response);

            /*--------- ANALISAR RESPOSTA ---------*/
            if (response_size > 0) {
                analisar_resposta(response, response_size, dns);
            }
        }

        
        /*============== COMPARAR DNS ====================*/
        

        comparar_dns(
            ips_encontrados,
            total_ips_dns,
            dns_servers,
            total_dns
        );
    }

    
    /*====== EXECUTAR AVALIACAO DE PERFORMANCE =======*/
    
    /* Executa o teste de 10 consultas consecutivas exigido */
    executar_benchmark_desempenho(dns_servers, total_dns);

    return 0;
}


/*=========== BENCHMARK DE DESEMPENHO ============*/


void executar_benchmark_desempenho(char *dns_servers[], int total_dns) {
    char *dom_controle = "www.example.com";
    unsigned char buffer[512];
    unsigned char response[512];
    
    /* Estruturas para armazenar e ordenar os resultados */
    typedef struct {
        char *ip;
        double min;
        double max;
        double media;
        int perdas;
    } Resultadodns;

    Resultadodns ranking[25];

    printf("\n\n");
    printf("##################################################\n");
    printf(" INICIANDO AVALIACAO DE DESEMPENHO (REQUISITO 2.4)\n");
    printf(" Executando 10 consultas por servidor para: %s\n", dom_controle);
    printf("##################################################\n");

    /* Monta a query apenas uma vez para o benchmark */
    int tamanho = montar_query(buffer, dom_controle);

    for (int dns = 0; dns < total_dns; dns++) {
        double t_min = 999999.0;
        double t_max = 0.0;
        double t_soma = 0.0;
        int perdas_cont = 0;

        printf("[BENCHMARK] Testando %s... ", dns_servers[dns]);
        fflush(stdout);

        for (int i = 0; i < 10; i++) {
            struct timeval inicio, fim;
            
            gettimeofday(&inicio, NULL);
            int res_size = enviar_query(buffer, tamanho, dns_servers[dns], response);
            gettimeofday(&fim, NULL);

            if (res_size < 0) {
                perdas_cont++;
            } else {
                double tempo = (fim.tv_sec - inicio.tv_sec) * 1000.0;
                tempo += (fim.tv_usec - inicio.tv_usec) / 1000.0;

                if (tempo < t_min) t_min = tempo;
                if (tempo > t_max) t_max = tempo;
                t_soma += tempo;
            }
            /* Pequena pausa de 20ms entre envios para nao inundar a rede */
            usleep(20000); 
        }

        ranking[dns].ip = dns_servers[dns];
        ranking[dns].perdas = perdas_cont;
        
        if (perdas_cont == 10) {
            ranking[dns].min = 0;
            ranking[dns].max = 0;
            ranking[dns].media = 999999.0; /* Vai para o fim do ranking */
        } else {
            ranking[dns].min = t_min;
            ranking[dns].max = t_max;
            ranking[dns].media = t_soma / (10 - perdas_cont);
        }
        printf("OK\n");
    }

    /* Algoritmo de ordenacao Bubble Sort para gerar o ranking pela media */
    for (int i = 0; i < total_dns - 1; i++) {
        for (int j = 0; j < total_dns - i - 1; j++) {
            if (ranking[j].media > ranking[j + 1].media) {
                Resultadodns temp = ranking[j];
                ranking[j] = ranking[j + 1];
                ranking[j + 1] = temp;
            }
        }
    }

    
    /*============= EXIBICAO DO RANKING ==============*/
    
    printf("\n====================================================================\n");
    printf(" RANKING FINAL DE DESEMPENHO (ORDENADO POR TEMPO MEDIO)\n");
    printf("====================================================================\n");
    printf("%-3s | %-16s | %-10s | %-10s | %-10s | %-6s\n", 
           "Pos", "Servidor DNS", "Min (ms)", "Max (ms)", "Media (ms)", "Perdas");
    printf("--------------------------------------------------------------------\n");

    for (int i = 0; i < total_dns; i++) {
        if (ranking[i].media == 999999.0) {
            printf("%02d  | %-16s | %-10s | %-10s | %-10s | %-5d/10\n",
                   i + 1, ranking[i].ip, "TIMEOUT", "TIMEOUT", "TIMEOUT", ranking[i].perdas);
        } else {
            printf("%02d  | %-16s | %-10.2f | %-10.2f | %-10.2f | %-5d/10\n",
                   i + 1, ranking[i].ip, ranking[i].min, ranking[i].max, ranking[i].media, ranking[i].perdas);
        }
    }
    printf("====================================================================\n\n");
}