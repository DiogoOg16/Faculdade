%% 

clc;
clear;

% ------------------------------ ETAPA 1 ------------------------------
seed = 21101980; % Matricula do Diogo

% Define parametros da planta
[a,p1,p2,wn,xi,z] = getvaluesT1(seed);

s = tf('s');     % Variavel S

% Funcao de transferencia
G = a*(p1/(s+p1))*(p2/(s+p2))*(wn^2/(s^2 + 2*xi*wn*s + wn^2))*((s+z)/z);

% Calculo dos polos e zeros
polos = pole(G)
zeros = zero(G)

% Gera Diagrama de Bode com assintotas
asymp(G,0.1,1000);

 
%figure
%step(G);

t = 0:0.01:20;    % Cria vetor de tempo

u1 = sin(1*t);    % Cria senoide 1 rad/s

 figure
lsim(G,u1,t)
 title('Response to sin(t)  (ω = 1 rad/s)')

u2 = sin(10*t);   % Cria senoide de 10 rad/s

 figure
 lsim(G,u2,t)
 title('Response to sin(10t)  (ω = 10 rad/s)')

% ------------------------------ ETAPA 2 ------------------------------
%% 

 figure
 margin(G) % Plota o Diagrama de Bode, mostrando Gm e Pm
 grid on

[Gm, Pm, Wcg, Wcp] = margin(G); % Wcg = -180°, Wcp = 0 dB
fprintf('Margem de ganho: %.4f\n', Gm) % Imprime valor de Gm
fprintf('Margem de fase: %.4f graus\n', Pm) % % Imprime valor de Pm

% MATLAB retorna gm como valor normal, entao eu fiz uma formula de conver-
% sao para dB
Gm_dB = 20*log10(Gm);
fprintf('Margem de ganho (dB): %.4f dB\n', Gm_dB)

Kmax = Gm;
fprintf('Kmax: %.4f\n', Kmax)

K = 1; % Controlador proporcional
% Neste caso Kp vai ser o do codigo original, mas abaixo tem teste usando o
% valor obtido por Bode
Kp = K * dcgain(G); % dcgain(G) = G(0), logo Kp = K * G(0)

G0_dB = 11.8; % Kp usando valor do Bode (em dB)
G0 = 10^(G0_dB/20); % converte de dB para escala normal
Kp_bode = K * G0;

fprintf('Kp (via Bode): %.4f\n', Kp_bode)
fprintf('Kp: %.4f\n', Kp_bode)

fprintf('Kp (via codigo): %.4f\n', Kp)
fprintf('Kp: %.4f\n', Kp)

% Continuei usando o Kp gerado pelo codigo por ter valor arredondado
ess = 1 / (1 + Kp);
fprintf('Erro em regime permanente: %.4f\n', ess)
%c)
% ===== Caso 1: K = 1 =====
K = 1;
T1 = feedback(K*G,1);

figure
step(T1)
title('Resposta em malha fechada (K = 1)')


% ===== Caso 2: K = Kmax =====
K = Kmax;
T2 = feedback(K*G,1);

figure
step(T2)
title('Resposta em malha fechada (K = Kmax)')


% ===== Caso 3: K > Kmax =====
K = 1.2*Kmax;
T3 = feedback(K*G,1);

figure
step(T3)
title('Resposta em malha fechada (K > Kmax)')
%% 

% ------------------------------ ETAPA 3 ------------------------------

% a)

K3 = 1
C3 = K3/s;
L3 = C3*G;

figure
margin(L3) % Plota o Diagrama de Bode, mostrando Gm e Pm
grid on

% b)
L_base = 1/s * G;

pm3 = -180 + 40;
[mag3, fase3, w3] = bode(L_base);
fase_vec = squeeze(fase3);
mag_vec = squeeze(mag3);

w_c = interp1(fase_vec, w3, pm3);

mag_wc = interp1(w3, mag_vec, w_c);

K_novo = 1 / mag_wc;

L_final = K_novo *L_base;

figure
margin(L_final)
grid on

% c)
Kp = dcgain(L_final);
Kv =  dcgain(s*L_final);

ep = 1/(1 + Kp);
ev = 1/Kv;

% Exibição formatada
fprintf('--- Análise de Erro em Regime ---\n')
fprintf('Kp: %f (Erro de degrau: %.4f)\n', Kp, ep)
fprintf('Kv: %.4f (Erro de rampa: %.4f)\n', Kv, ev)


