%01/04/26
clc;
clear all;
close all;

%a)
s = tf('s');
Ga = 10/(s^2 + 3*s + 2);
figure(1)
step(Ga);
grid on;

figure(2);
step(Ga*s);
grid on;

L = 0.18;

T= 2;

K = 1.2*(T/L);
Ti = 2*L;
Td = L; %L/2

Tf = 0.01;

P = K;
I = K/Ti;
D =  K*Td;

N = 1/Tf;
wf = 6;

%% 


%b)
Gb = 1/s*(s+1)*(s+5);
figure(3)

Tf = 0.01;

P = K;
I = K/Ti;
D =  K*Td;

N = 1/Tf;