clc
clear all
close all
s=tf('s');

% Trabalho T2 - Projeto de Sistemas de Controle
% PUCRS - Escola Politécnica
% Prof. Dr. Rafael Castro
%
% Projeto de Compensadores Dinâmicos para Controle
% de Velocidade de Cruzeiro em Automóveis

%% Função de Transferência G(s) da Planta

% Insira sua matrícula (sem DV) dentro dos parênteses abaixo:
[ a , b , c ] = getvaluesT2( 21101980 );
% Atenção: não sobrescrever os parâmetros (a,b,c).

G = a/( s^2+b*s+c );
%                      |------|
% Pedal Acelerador --> | G(s) | --> Velocidade do Automóvel
%      [%]             |------|              [km/h]

%% Diagrama de Bode da Planta

% Espectro de frequência [rad/s]
W = 10.^(-4:0.01:4)';

figure(1)
hold all
bode(G,W)
grid on

%% Utilize este espaço para projetar seu controle

%% Caso 1: Sem compensador

C1 = 1;
L1 = C1*G;

figure
margin(L1)
grid on

[Gm1, Pm1, Wcg1, Wcp1] = margin(L1);

% Erro em regime permanente
Kp1 = dcgain(L1);
ep1 = 1/(1+Kp1)
%% Caso 2: Apenas ganho

w = 10;
[mag, ~] = bode(G, w);
mag = squeeze(mag);

K = 1/mag;

C2 = K;
L2 = C2*G;

figure
margin(L2)
grid on

[Gm2, Pm2, Wcg2, Wcp2] = margin(L2);

% Erro em regime permanente
Kp2 = dcgain(L2);
ep2 = 1/(1+Kp2)

%% Caso 3: Ganho + atraso

beta = 50;        % aumenta ganho em baixa frequência
T2 = 10/10;       % coloca polo/zero bem abaixo de 10 rad/s

C_lag = (T2*s + 1)/(beta*T2*s + 1);

C3 = K * C_lag;
L3 = C3*G;

figure
margin(L3)
grid on

Kp3 = dcgain(L3);
ep3 = 1/(1+Kp3)

%% Caso 4: Ganho + avanço

alpha = 0.1;                 % controla quanto de fase adiciona
T1 = 1/(10*sqrt(alpha));     % centraliza em 10 rad/s

C_lead = (T1*s + 1)/(alpha*T1*s + 1);

C4 = K * C_lead;
L4 = C4*G;

figure
margin(L4)
grid on

Kp4 = dcgain(L4);
ep4 = 1/(1+Kp4)

%% Caso 5: Compensador completo

% 1) Definição da Planta e Parâmetros
[a, b, c] = getvaluesT2(21101980);
s = tf('s');
G = a/(s^2 + b*s + c);
w_desejado = 10;

% 2) Ganho para Erro em Regime Permanente (ep <= 10^-4)
Kp_planta = dcgain(G);
beta = 10000 / Kp_planta; 

% 3) Compensador de Avanço (Lead)
% Aumentamos o alpha para reduzir a Margem de Fase para a meta (60-70)
alpha = 0.25; 
T1 = 1 / (w_desejado * sqrt(alpha));
C_lead = (T1*s + 1) / (alpha*T1*s + 1);

% 4) Compensador de Atraso (Lag)
% Aumentamos o T2 para afastar ainda mais o atraso de fase dos 10 rad/s
T2 = 200 / w_desejado; 
C_lag = (T2*s + 1) / (beta*T2*s + 1);

% 5) Ajuste Fino de Ganho e Controlador Final
% Primeiro, calculamos quanto de ganho falta para cruzar em 10 rad/s
C_provisorio = beta * C_lead * C_lag;
[mag_atual, ~] = bode(C_provisorio * G, w_desejado);
K_ajuste = 1 / squeeze(mag_atual); % Ganho necessário para 0dB em 10 rad/s

% Controlador final com o ajuste exato
C5 = K_ajuste * C_provisorio;
L5 = C5 * G;

% 6) Validação dos Requisitos
figure
margin(L5)
grid on

Kp5 = dcgain(L5);
ep5 = 1 / (1 + dcgain(L5))
[Gm, Pm, Wcg, Wcp] = margin(L5)