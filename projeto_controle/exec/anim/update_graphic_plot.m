function update_graphic_plot( h , G , ka )
%UPDATE_GRAPHIC_PLOT Summary of this function goes here
%   Detailed explanation goes here

n = size(h,1);

for i=1:n
    set(h(i),'XData',G(1,:,i,ka),'YData',G(2,:,i,ka),'ZData',G(3,:,i,ka));
end

end

