function [ us ] = sat( u , u_max )
%SAT Summary of this function goes here
%   Detailed explanation goes here

    us = min( max( u , -u_max ) , u_max );
     
end

