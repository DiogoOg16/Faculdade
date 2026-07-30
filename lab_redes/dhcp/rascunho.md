<!-- Diogo Klafke Ogochi -->


## a. Capture todos os pacotes que envolvem o processo de alocação de IP via DHCP, incluindo DHCPDISCOVER, DHCPOFFER, DHCPREQUEST, e DHCPACK.
## b. Salve a captura para análise posterior.
## c. Abra a captura de pacotes no Wireshark ou em outra ferramenta de análise de pacotes.
## d. Identifique os pacotes de cada etapa do processo DHCP:• DHCPDISCOVER: Pacote enviado pelo cliente para descobrir servidores DHCP disponíveis. DHCPOFFER: Resposta do servidor DHCP com uma oferta de endereço IP.DHCPREQUEST: Pacote enviado pelo cliente para confirmar a oferta e solicitar o endereço IP. DHCPACK: Confirmação final do servidor DHCP, atribuindo o endereço IP ao cliente.
## e. Para cada tipo de pacote (DHCPDISCOVER, DHCPOFFER, DHCPREQUEST, DHCPACK), analise os seguintes campos:
## Identificador da Transação (Transaction ID): Verifique se os pacotes estão corretamente associados entre o cliente e o servidor.• Endereço MAC do Cliente: Verifique o endereço MAC do cliente em cada mensagem.• Endereço IP Oferecido: Identifique o endereço IP oferecido pelo servidor e o que foi aceito pelo cliente.• Leases e Opções DHCP: Verifique o tempo de lease (duração do IP atribuído) e outras opções fornecidas (como o gateway padrão, DNS, etc.)

## f) 
###i.os campos como o flag Broadcast e as opções DHCP, que podem incluir informações sobre o tempo de lease, roteadores, DNS, etc.

### ii. em qual protocolo de transporte os pacotes DHCP são transportados. Verifique o motivo pelo qual este protocolo é utilizado.

### iii. quais as mensagens DHCP que são trocadas entre cliente e servidor e a ordem em que acontecem. Analise também quando elas ocorrem e se o fluxo é sempre o mesmo. Por exemplo, na primeira vez que o host é configurado, na renovação de um endereço e na liberação de um endereço.

### iv. quais os endereços de enlace, rede e transporte são utilizados em cada uma das mensagens e por quê.

### v. quais são as informações que devem constar no pacote DHCP Discover e por quê?

### vi. quais são as informações que devem constar no pacote DHCP Offer e por quê?

### vii. quais são as informações que devem constar no pacote DHCP Request e por quê?

### viii. quais são as informações que devem constar no pacote DHCP ACK e por quê?

### g. Certifique-se de que os pacotes estão sendo retransmitidos corretamente em caso de falhas (ex. ausência de DHCPACK).
