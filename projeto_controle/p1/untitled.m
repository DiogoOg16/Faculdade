clear; clc; close all;
s = tf('s');

%% =========================
%% Questão 1 e 4 - Tudo consolidado
s = tf('s');
Ga = 10 / ((s+1)*(s+2)*(s+10));

% --- PARTE 1: Ziegler-Nichols (Método 1 - Curva de Reação) ---
[y, t] = step(Ga);
K_estatico = dcgain(Ga);

dy = diff(y);
dt = diff(t);
inclinacao = dy ./ dt;
[R, idx] = max(inclinacao);

L = t(idx) - y(idx)/R; % Atraso
T = K_estatico/R;       % Constante de tempo

figure('Name', 'Diagrama de Bode - Planta Ga');

% O comando 'margin' gera o gráfico de Bode com as margens de Ganho e Fase destacadas
margin(Ga);

% Melhorar a visualização
grid on;

% Parte 2: Margens de Estabilidade (O que você pediu de volta)
% Vamos olhar as margens da planta Ga pura primeiro
[Gm, Pm, Wcg, Wcp] = margin(Ga);

% Convertendo Gm para dB para facilitar sua leitura no papel
Gm_db = 20*log10(Gm);

% Ganhos PID por ZN
Kp_zn = 1.2*(T/(K_estatico*L));
Ti_zn = 2*L;
Td_zn = 0.5*L;

% --- PARTE 2: Análise de Margens (Para o Compensador Lag) ---
% Ganho K para erro < 1% (Calculado no papel: K=200)
K_projeto = 200;
Gk = K_projeto * Ga;

% --- OUTPUTS NO TERMINAL ---
fprintf('=== RESULTADOS ZIEGLER-NICHOLS (MÉTODO 1) ===\n');
fprintf('L = %.4f | T = %.4f | K_planta = %.2f\n', L, T, K_estatico);
fprintf('PID: Kp = %.4f | Ti = %.4f | Td = %.4f\n\n', Kp_zn, Ti_zn, Td_zn);

fprintf('=== DADOS PARA COMPENSADOR LAG (ERRO < 1%%) ===\n');
fprintf('Ganho K escolhido: %.0f\n', K_projeto);
[Gm, Pm, Wcg, Wcp] = margin(Gk);
fprintf('Margem de Fase com Ganho K (sem compensador): %.2f graus\n', Pm);
fprintf('Frequência de Cruzamento: %.2f rad/s\n', Wcp);

% --- FIGURAS ---
% Figura 1: Resposta ao degrau e Reta Tangente (Questão 4)
figure('Name', 'Analise Ziegler-Nichols');
plot(t, y, 'LineWidth', 2); hold on;
linha_tangente = R*(t - L);
plot(t, linha_tangente, '--r');
ylim([0 K_estatico*1.2]); xlim([0 t(end)]);
grid on; title('Metodo 1 ZN - Curva de Reação');

% Figura 2: Diagrama de Bode (Para o Projeto do Lag)
figure('Name', 'Projeto do Compensador');
margin(Gk); % Mostra o sistema com o ganho K=200
grid on;
%% =========================
%% Sistema (b)
s = tf('s');
Gb = (s + 20) / (s*(s+1)*(s+10));

figure;
margin(Gb);
grid on;
title('Margens - Sistema (b)');


% Encontrar ganho crítico automaticamente
[GM, PM, Wcg, Wcp] = margin(Gb);

Ku = GM;          % Ganho crítico (Margem de Ganho em valor absoluto)
Pu = 2*pi / Wcg;  % CORREÇÃO: Usamos Wcg (frequência onde a fase é -180)

% Ziegler-Nichols (método oscilação - Tabela da direita da sua imagem)
Kp_b = 0.6 * Ku;
Ti_b = 0.5 * Pu;
Td_b = 0.125 * Pu;

% Montando o PID
Ki_b = Kp_b / Ti_b;
Kd_b = Kp_b * Td_b;
C_b = pid(Kp_b, Ki_b, Kd_b);


% 1. Fechar a malha (Planta Gb controlada por C_b)
T_feedback_b = feedback(C_b * Gb, 1);

% 2. Plotar a resposta ao degrau do sistema controlado
figure;
step(T_feedback_b);
grid on;
title('Resposta ao Degrau em Malha Fechada - Sistema (b) com PID');
xlabel('Tempo (s)');
ylabel('Amplitude');

% 3. Verificar as características (Opcional, mas ajuda muito)
stepinfo(T_feedback_b)


fprintf('\nSistema (b) - ZN ganho crítico:\n');
fprintf('Ku (Ganho Crítico) = %.4f\n', Ku);
fprintf('Pu (Período Crítico) = %.4f s\n', Pu);
fprintf('Kp = %.4f\n', Kp_b);
fprintf('Ki = %.4f\n', Ki_b);
fprintf('Kd = %.4f\n', Kd_b);
%% Função (c): Gc(s) = 40(s + 1) / [s(s^2 + s + 100)]
Gc = 40*(s + 1) / (s*(s^2 + s + 100));

figure;
bode(Gc);
grid on;
title('Diagrama de Bode - Sistema (c)');

% Constantes de erro
Kp_c = dcgain(Gc);
Kv_c = dcgain(s*Gc);

ep_c = 1/(1 + Kp_c);
ev_c = 1/Kv_c;

fprintf('\nSistema (c):\n');
fprintf('Kp = %.4f\n', Kp_c);
fprintf('Kv = %.4f\n', Kv_c);
fprintf('ep = %.4f\n', ep_c);
fprintf('ev = %.4f\n', ev_c);