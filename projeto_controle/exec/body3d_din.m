function [ dx ] = body3d_din( x , u , m , J , Ft , Fr , Qt , Qr  , g )
% Newtonian equations of motion for generic 3D rigid body
%
% x = [ q ; w ; p ; v ]
%
%
% q -> 3D orientation quaternion
% w -> angular velocity
% p -> position vector
% v -> velocity vector

n = x(1);
e = x(2:4);
w = x(5:7);
v = x(11:13);
W = x(14:17);
I = eye(3);

% Actuator Dynamics

dW = -20*W + 20*u;

% Skew Matrices

Se = SS(e);
Sw = SS(w);

% Rotation Matrix

R = I + 2*n*Se + 2*Se^2;

% Rotational dynamics

M = Qr*W;

Gq = (1/2)*[ -e'
              n*I+Se ];

dq = Gq*w;

dw = J \ ( M - Sw*J*w - Fr*w );

% Translational dynamics

F = Qt*W;

dp = v;

dv = m*I \ ( R*F - R*Ft*R'*v ) - g;

% Output derivatives

dx = [ dq ; dw ; dp ; dv ; dW ];


end

