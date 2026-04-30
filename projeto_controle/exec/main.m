%% Clear variables

clc
clear all
close all

%% Include Libraries

% Quaternion math package
addpath('qlib');

% 3D animation package
addpath('anim');

%% System Parameters

run parameters

%% PID Control Tuning

Kp = 26;
Ki = 0;
Kd = 0;

% Kcr = ...
% Pcr = ...
% K = 0.6 *Kcr;
% Ti=Pcr/2
% Td=Pcr/4
% Kp = K
% Ki = K/Ti
% Kd = K*Td;

%% Simulation Parameters

ttotal = 10;
T = 1e-3;

N = round(ttotal/T)+1;

t = T*( 0:(N-1) );

x = zeros(17,N); 
u = zeros(4,N);

% x = [ q ; w ; p ; v ]
%
% q -> 3D orientation quaternion
% w -> angular velocity
% p -> global position vector
% v -> global velocity vector

th0 = (pi/180)*(-4);           % initial rotation magnitude
ax0 = vnormalize([0 0 1]');    % initial rotation axis
q0  = aa2q( th0 , ax0 );       % initial quaternion

w0  = [0  0   0]';               % initial angular velocity
p0  = [0  0  -1]';               % initial position 
v0  = [0  0   0]';               % initial velocity
W0  = u_bar;

x(:,1) = [ q0 ; w0 ; p0 ; v0 ; W0 ];

x0 = [ q2R(q0)'*p0 
       q2R(q0)'*v0
       sign(q0(1))*q0(2:4)
       w0                  ];
  
%% Main Simulation Loop

disp('Simulating the system...')

for k = 1:N
        
    % Control Input
    
    u(:,k) = control_law( x(:,k) , Kp , Ki , Kd , T );
    
    if k == N
        break
    end
    
    % System dynamics
    
    dx = body3d_din( x(:,k) , u(:,k) , m , J , Ft , Fr , Qt , Qr , g );
    
    % Simulation integrator
    
    x(:,k+1) = T*dx + x(:,k);
    
    % Normalize the simulated quaternion
    
    x(1:4,k+1) = qnormalize( x(1:4,k+1) );
    
    if (x(10,k+1)>1.5)
        disp('Warning: drone collided with the ceiling!')
        break
    elseif  (x(10,k+1)<-1.5)
        disp('Warning: drone collided with the ground!')
        break
    end
    
end
kf = k;
%% Organize the data

t = t(1:kf);
x = x(:,1:kf);
u = u(:,1:kf);

q = x(1:4,:);
w = x(5:7,:);
p = x(8:10,:);
v = x(11:13,:);

disp('Plotting results...')

%% 3D Animation

if 1
animate_quadrotor(t,x,a,qeye,[0;0;0],T);
end

%% Results

line = 2;

figure
subplot(2,1,1)
plot([0 ttotal],[0 0],'r--','Linewidth',1);
hold on
plot(t,p(3,:),'k','Linewidth',line);
grid on
xlabel('t [s]')
ylabel('z [m]')

subplot(2,1,2)
plot(t,u(1,:),'b','Linewidth',line);
grid on
ylabel('control input [N]')
xlabel('t [s]')

