%% System parameters

% Mass [kg]
m = 4.34;

% Rotational Moment of Inertia [kgm^2]
J = diag( [8.2e-2  8.45e-2  1.377e-1] );

% Translational Aerodynamic Friction [kg/s]
Ft = diag( [5 5 5] ); 

% Rotational Aerodynamic Friction [kgm^2/s]
Fr = diag( [0  0  0] ); 

% Rotor displacement to center of mass [m]
d  = 0.315;

% Rotor gyroscopic constant [-]
c  = 2.54e-2;

% Maximum rotor thrust [N]
u_max = inf;

% Gravity Acceleration [m/s^2]
g = [0;0;9.81];

%% Kinematic parameters
%              
% |--->       y        <---|
% | ( u2 )    ^     ( u1 ) |  
%     \       |       / 
%        \    |    /
%           \ | /
%             O -------> x
%           / z \
%        /         \
%     /               \
% | ( u3 )           ( u4 ) |
% |--->                 <---|
%

a = d*cos(pi/4);
b = c*d;

% Translational Kinematics
%      u1  u2  u3  u4
Qt = [ 0   0   0   0     % Fx
       0   0   0   0     % Fy
       1   1   1   1 ];  % Fz

% Rotational Kinematics
%      u1  u2   u3   u4
Qr = [+a   +a   -a   -a       % Mx
      -a   +a   +a   -a       % My
      +b   -b   +b   -b  ];   % Mz
  
u_bar = pinv(Qt)*m*g;  % control input equilibirum point [N]
