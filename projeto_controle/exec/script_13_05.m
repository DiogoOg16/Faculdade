clc;
clear all;


%Diagramas de Fluxo de Sinal do Espaço de Estados

% X' = Ax + Bu
%Y = Cx +Du


%% Constantes

m = 1;
b = 1;
k =1;

%%
A = [0      1
    -k/m    -b/m];

B = [0;1/m];

C= [1 0];
D= 0;

%% FUNC transferencia equiavalente
s = tf('s')

I = eye(2);
Gs = C*inv(s*I-A)*B+D;
%% Cond Ini

p0 = 1; %pos inicial
v0 = 2; %vel inicial
x0 = [p0;v0]; 



