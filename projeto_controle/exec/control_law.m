function u = control_law( x , Kp , Ki , Kd , T)

y = x(10); % measured drone height
r = 0;     % drone height setpoint

% PID Digital Implementation

wf = 1.5;
persistent rf
if isempty(rf)
    rf = y;
end
rf = rf + T*(wf*r-wf*rf);

e = rf-y;

up = Kp*e;

persistent ui
if isempty(ui)
    ui = 5;
end
ui = ui + T*Ki*e;

persistent ea
if isempty(ea)
    ea = 0;
end
ud = Kd*(e-ea)/T;
ea = e;

u = up + ui + ud;

if u < 0
   u = 0;
end

end

