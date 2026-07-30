% T4 - Diogo e Giorgia - codigo do matlab

clc;
clear;
close all;

% MATRIZES DO MOTOR (T3)

A = [ 0   1    0;
      0 -50   50;
      0  -9   -9];

B = [0;
     0;
     1];

C = [1 0 0];

D = 0;

%  Ganhos calculados 

K = [2.4 27.48 -44];

alpha = 2.4;

% SISTEMA EM MALHA FECHADA

Acl = A - B*K;
Bcl = B*alpha;
sys_cl = ss(Acl,Bcl,C,D);

disp('Autovalores da malha fechada:')
eig(Acl)

figure;
step(sys_cl);
grid on;
title('Resposta ao Degrau - Controle por Realimentação de Estados');

% condicoes iniciais
x0 = [0.5;
      0.1;
      1];

% REFERENCIA
% r(t)=0 até 5s
% r(t)=1 após 5s

t = 0:0.001:10;

r = zeros(size(t));
r(t>=5) = 1;

[y,t,x] = lsim(sys_cl,r,t,x0); % Simulacao

% posicao angular
figure;
plot(t,y,'LineWidth',2);
grid on;
xlabel('Tempo (s)');
ylabel('\theta (rad)');
title('Posição Angular');

% Estados internos
figure;
plot(t,x(:,1),'LineWidth',2);
hold on;
plot(t,x(:,2),'LineWidth',2);
plot(t,x(:,3),'LineWidth',2);

grid on;

xlabel('Tempo (s)');
ylabel('Estados');

legend('\theta','\omega','i_a');

title('Estados Internos do Sistema');

% Sinal de controle
u = zeros(length(t),1);

for k = 1:length(t)
    u(k) = -K*x(k,:)' + alpha*r(k);
end

figure;
plot(t,u,'LineWidth',2);
grid on;

xlabel('Tempo (s)');
ylabel('u(t)');

title('Sinal de Controle');