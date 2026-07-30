% T4 - Diogo e Giorgia - codigo do matlab corrigido e unificado
clc;
clear;
close all;

% =========================================================================
% ETAPA I: MATRIZES E CONTROLE POR REALIMENTAÇÃO DE ESTADOS
% =========================================================================

% MATRIZES DO MOTOR (T3)
A = [ 0   1    0;
      0 -50   50;
      0  -9   -9];
B = [0;
     0;
     1];
C = [1 0 0];
D = 0;

% Ganhos calculados do controlador
K = [2.4 27.48 -44];
alpha = 2.4;

% SISTEMA EM MALHA FECHADA DIRETA
Acl = A - B*K;
Bcl = B*alpha;
sys_cl = ss(Acl,Bcl,C,D);

disp('Autovalores da malha fechada do controlador:')
disp(eig(Acl))

figure;
step(sys_cl);
grid on;
title('Resposta ao Degrau - Controle por Realimentação de Estados');

% Condições iniciais da planta
x0 = [0.5; 0.1; 1];

% REFERENCIA
% r(t)=0 até 5s, r(t)=1 após 5s
t = 0:0.001:10;
r = zeros(size(t));
r(t>=5) = 1;

[y,t,x] = lsim(sys_cl,r,t,x0); % Simulacao

% Posição angular - Controle Direto
figure;
plot(t,y,'LineWidth',2);
grid on;
xlabel('Tempo (s)');
ylabel('\theta (rad)');
title('Posição Angular - Sem Observador');

% Estados internos - Controle Direto
figure;
plot(t,x(:,1),'LineWidth',2);
hold on;
plot(t,x(:,2),'LineWidth',2);
plot(t,x(:,3),'LineWidth',2);
grid on;
xlabel('Tempo (s)');
ylabel('Estados');
legend('\theta','\omega','i_a');
title('Estados Internos do Sistema - Sem Observador');

% Sinal de controle - Controle Direto
u = zeros(length(t),1);
for k = 1:length(t)
    u(k) = -K*x(k,:)' + alpha*r(k);
end
figure;
plot(t,u,'LineWidth',2);
grid on;
xlabel('Tempo (s)');
ylabel('u(t)');
title('Sinal de Controle - Sem Observador');

% =========================================================================
% ETAPA II: PROJETO E SIMULAÇÃO DO OBSERVADOR DE ESTADOS
% =========================================================================

% Polos escolhidos para o observador: [-8, -9, -10]
syms s L1 L2 L3
L_sym = [L1; L2; L3];
M = s*eye(3) - (A - L_sym*C);
P_obs = collect(det(M), s);
coef_obs = coeffs(P_obs, s);

P_desejado = expand((s + 8)*(s + 9)*(s + 10));
coef_desejado = coeffs(P_desejado, s);

eq1 = coef_obs(1) == coef_desejado(1);
eq2 = coef_obs(2) == coef_desejado(2);
eq3 = coef_obs(3) == coef_desejado(3);

solucao = solve([eq1, eq2, eq3], [L1, L2, L3]);
L = double([solucao.L1; solucao.L2; solucao.L3]);

disp('Matriz de Ganhos L calculada analiticamente:')
disp(L)

% Matrizes do sistema dinâmico usando o Erro de Observação: z = [x; e]
% dx/dt = (A - B*K)*x + B*K*e + B*alpha*r
% de/dt = (A - L*C)*e
A_ss = [ A - B*K,    B*K;
         zeros(3),  A - L*C ];
B_ss = [ B*alpha;
         zeros(3,1) ];

% Coletar todos os estados na simulação para o vetor de saída: [x; e]
C_ss = eye(6);
D_ss = zeros(6,1);
sys_completo = ss(A_ss, B_ss, C_ss, D_ss);

disp('Autovalores da matriz aumentada A_ss (Validação dos polos):')
disp(eig(A_ss))

%% Cenário 1: Condições iniciais idênticas (x_hat(0) = x(0) -> e(0) = [0;0;0])
e0_cen1 = [0; 0; 0];
z0_cen1 = [x0; e0_cen1];

[z_cen1, ~] = lsim(sys_completo, r, t, z0_cen1);

x_cen1 = z_cen1(:, 1:3);
erro_obs1 = z_cen1(:, 4:6);
x_hat_cen1 = x_cen1 - erro_obs1;

figure;
plot(t, x_cen1(:,1), 'b', 'LineWidth', 2); hold on;
plot(t, x_hat_cen1(:,1), 'r--', 'LineWidth', 2);
grid on;
xlabel('Tempo (s)');
ylabel('\theta (rad)');
title('Cenario 1: Posicao Angular Real vs Estimada (x0 estimado = x0 real)');
legend('theta Real', 'theta Estimado');

%% Cenário 2: Condições iniciais do observador zeradas (x_hat(0) = 0 -> e(0) = x(0))
e0_cen2 = x0; 
z0_cen2 = [x0; e0_cen2];

[z_cen2, ~] = lsim(sys_completo, r, t, z0_cen2);

% Atribuição CORRETA das variáveis após a simulação
x_cen2 = z_cen2(:, 1:3);
erro_obs2 = z_cen2(:, 4:6); % Erro direto: e(t) = x(t) - x_hat(t)
x_hat_cen2 = x_cen2 - erro_obs2;

disp('Análise de valores extremos da posição real no Cenário 2:')
fprintf('Mínimo de theta real: %f\n', min(x_cen2(:,1)));
fprintf('Máximo de theta real: %f\n', max(x_cen2(:,1)));

figure;
plot(t, x_cen2(:,1), 'b', 'LineWidth', 2); hold on;
plot(t, x_hat_cen2(:,1), 'r--', 'LineWidth', 2);
grid on;
xlabel('Tempo (s)');
ylabel('\theta (rad)');
title('Cenario 2: Posicao Angular Real vs Estimada (x0 estimado = 0)');
legend('theta Real', 'theta Estimado');

% Gráfico do Erro de Estimação (Cenário 2)
figure;
plot(t, erro_obs2(:,1), 'LineWidth', 2); hold on;
plot(t, erro_obs2(:,2), 'LineWidth', 2);
plot(t, erro_obs2(:,3), 'LineWidth', 2);
grid on;
xlabel('Tempo (s)');
ylabel('Erro de Estimação');
title('Cenario 2: Erro entre Estados Reais e Estimados [x(t) - x_e(t)]');
legend('Erro de theta', 'Erro de omega', 'Erro de ia');

%% =========================================================================
% ITEM (d): ADIÇÃO DE RUÍDO BRANCO NO SENSOR
% =========================================================================

% Configurações equivalentes ao Band-Limited White Noise do Simulink
noise_power = 1e-6;
sample_time = 1e-2;
num_matricula = 123456; % Substitua pelo seu número de matrícula real

rng(num_matricula); % Define a Seed conforme solicitado
std_dev = sqrt(noise_power / sample_time);
ruido = std_dev * randn(size(t));

% Aplicação do ruído na saída nominal medida y(t) (Baseado no Cenário 1 estável)
y_nominal = x_cen1(:,1); 
y_ruidoso = y_nominal + ruido';

% Filtragem pelo observador de estados (y_hat(t) = C * x_hat)
y_filtrado = x_hat_cen1(:,1);

figure;
plot(t, y_ruidoso, 'g', 'LineWidth', 1); hold on;
plot(t, y_filtrado, 'r', 'LineWidth', 2);
grid on;
xlabel('Tempo (s)');
ylabel('\theta (rad)');
title('Item (d): Sinal Medido Ruidoso y(t) vs Sinal Filtrado pelo Observador');
legend('y(t) Medido (Com Ruido)', 'y_hat(t) Filtrado pelo Observador');