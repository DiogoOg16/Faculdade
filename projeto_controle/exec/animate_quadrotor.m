function animate_quadrotor( t , x , a , qr , pr , T )

anim_speed = 30;

% Animation sampling
Ta = anim_speed*T;

% Animation period
P = [0 t(end)];

%% Data extraction

q = x(1:4,:);
p = x(8:10,:);

%% Animation period

N = length( t );
T = t(end) / (N-1);

k0 = (P(1)/T)+1;
kf = (P(2)/T)+1;

Na = (kf-k0)+1;

%% Plot Limits

clearance = 0.5;

px_max = max( p(1,k0:kf) ) + clearance;
px_min = min( p(1,k0:kf) ) - clearance;

py_max = max( p(2,k0:kf) ) + clearance;
py_min = min( p(2,k0:kf) ) - clearance;

%pz_max = max( p(3,k0:kf) ) + clearance;
%pz_min = min( p(3,k0:kf) ) - clearance;
pz_max = 1.7;
pz_min = -1.5;

%% Graphics construction

% Graphics arrays structure:
%
% ( coordinates , points , objects , samples )
%
% Sufixes
% _0 -> global frame
% _1 -> local vehicle frame
% _t -> target frame
% _b -> blade  frame

hr = 0.05; % rotor height

br = 0.1;  % blade radius

np = 20;   % poly size to approximate circle

ang = linspace(0,2*pi,np);

blade_b = br*[ sin(ang)
               cos(ang)
               0*ang    ];
           
blade_b = [ blade_b blade_b(:,1) ];

blade_1(:,:,1) = add( blade_b , [  a ;  a ; hr ] );
blade_1(:,:,2) = add( blade_b , [ -a ;  a ; hr ] );
blade_1(:,:,3) = add( blade_b , [ -a ; -a ; hr ] );
blade_1(:,:,4) = add( blade_b , [  a ; -a ; hr ] );

rotor_1(:,:,1) = [ a a 
                   a a
                   0 hr ];
                   
rotor_1(:,:,2) = [ -a -a
                    a  a
                    0  hr ];
                   
rotor_1(:,:,3) = [ -a -a
                   -a -a
                    0  hr ];
                
rotor_1(:,:,4) = [  a  a
                   -a -a
                    0  hr  ];                                  
                
frame_1(:,:,1) = [ -a   a 
                   -a   a   
                    0   0  ]; 
             
frame_1(:,:,2) = [ -a   a 
                    a  -a   
                    0   0  ]; 
             
com_1 = [  0 
           0  
           0  ]; 
             
u = sqrt(2)*a;
       
axes_1(:,:,1) = [ 0  u 
                  0  0
                  0  0 ];
    
axes_1(:,:,2) = [ 0  0 
                  0  u
                  0  0 ];
              
axes_1(:,:,3) = [ 0  0 
                  0  0
                  0  u ];
              
              
target_t(:,:,1) = [ px_min   px_max
                    0        0
                    0        0      ];
                    
target_t(:,:,2) = [ 0        0
                    py_min   py_max
                    0        0      ];   
                    
target_t(:,:,3) = [ 0        0
                    0        0
                    pz_min   pz_max ];                

%% Trails

trail = zeros(3,N);
    
%% Graphics style proprieties

             % R  G  B   
axes_color = [ 0  0  1    % x = blue
               1  0  0    % y = red
               0  1  0 ]; % z = green

axes_style = '-';
axes_line  = 3;
axes_mark  = 1;

               % R  G  B   
target_color = [ 0  0  1    % x = blue
                 1  0  0    % y = red
                 0  1  0 ]; % z = green

target_style = '--';
target_line  = 1;
target_mark  = 1;

              % R  G  B   
frame_color = [ 0  0  0    
                0  0  0 ];
 
frame_style = '-';
frame_line  = 6;
frame_mark  = 1;

              % R  G  B   
rotor_color = [ 0  0  0    
                0  0  0 
                0  0  0 
                0  0  0 ];
 
rotor_style = '.-';
rotor_line  = 2;
rotor_mark  = 40;


              % R   G    B   
blade_color = [ 0.5 0.5  0.5    
                0.5 0.5  0.5 
                0.5 0.5  0.5 
                0.5 0.5  0.5 ];
 
blade_style = '-';
blade_line  = 2;
blade_mark  = 1;

            % R  G  B   
com_color = [ 0  0  0 ];
 
com_style = '.';
com_line  = 1;
com_mark  = 60;

trail_color = [0   0   0];

%% Global frame transformations

axes_0  = zeros(3,2,3,Na);
frame_0 = zeros(3,2,2,Na);
rotor_0 = zeros(3,2,4,Na);
blade_0 = zeros(3,np+1,4,Na);
com_0   = zeros(3,1,1,Na);

tstr = repmat([' '],Na,1);

ka = 0;

disp('Pre-rendering graphics...')

for k=k0:kf
    
    if rem( t(k) , Ta ) == 0
        
        ka = ka + 1;
        
        % Timestamp
        
        str = sprintf(['time [s] = ' num2str(t(k), '%3.2f')]);
        tstr(ka,1:length(str))=str;
               
        % Rotate/Translate Graphics
        
        com_0(:,:,:,ka)   = transrot_graphic( com_1  , q(:,k)  , p(:,k)  );
        
        axes_0(:,:,:,ka)  = transrot_graphic( axes_1  , q(:,k) , p(:,k)  );
        
        frame_0(:,:,:,ka) = transrot_graphic( frame_1 , q(:,k) , p(:,k)  );
        
        rotor_0(:,:,:,ka) = transrot_graphic( rotor_1  , q(:,k) , p(:,k)  );
        
        blade_0(:,:,:,ka) = transrot_graphic( blade_1  , q(:,k) , p(:,k)  );
            
        % Trails
        
        trail(:,ka) = p(:,k);
                
    end
        
end

target_0 = transrot_graphic( target_t  , qr  , pr );

%% Discard unused samples

Na = ka;

tstr = tstr(1:Na,:);

axes_0  = axes_0(:,:,:,1:Na);
frame_0 = frame_0(:,:,:,1:Na);
rotor_0 = rotor_0(:,:,:,1:Na);
blade_0 = blade_0(:,:,:,1:Na);
com_0   = com_0(:,:,:,1:Na);

trail = trail(:,1:Na);

%% Plots creation

figure
subplot(1,2,1)

set(gcf,'Position',[ 0   50   1016   615]);

% Target
                  
target_pp  = create_graphic_plot( target_0 , target_color  , target_style , target_line , target_mark  );

% Trails

%trail_pp   = create_trail_plot( trail , trail_color  );

% Graphic objects

axes_pp  = create_graphic_plot( axes_0  , axes_color   , axes_style  , axes_line  , axes_mark   );

frame_pp = create_graphic_plot( frame_0 , frame_color  , frame_style , frame_line , frame_mark  );

rotor_pp = create_graphic_plot( rotor_0 , rotor_color  , rotor_style , rotor_line , rotor_mark  );

blade_pp = create_graphic_plot( blade_0 , blade_color  , blade_style , blade_line , blade_mark  );

com_pp   = create_graphic_plot( com_0   , com_color    , com_style   , com_line   , com_mark    );

tt = title( tstr(1,:) );

% Title

set(tt,'FontName','Courier New');
set(tt,'FontSize',12);

% Figure proprieties

grid on
axis equal

xlim( [px_min px_max] );
ylim( [py_min py_max] );
zlim( [pz_min pz_max] );

xlabel('x [m]')
ylabel('y [m]')
zlabel('z [m]')

subplot(1,2,2)

zplot = plot(NaN*t,NaN*p(3,:),'k','Linewidth',2);
ylabel('z [m]')
xlabel('t [s]')
grid on
ylim([-1.5 1.5])
xlim([0 t(end)])
drawnow

%% Run the animation

% while 1
%     
% key = waitforbuttonpress;
% 
% if key == 1
%     break
% end
% 
% end

disp('Running animation...')

for ka=2:(Na-1)
    tic
        % Update title
    
            set(tt,'String',tstr(ka,:));
            
        % Update plot
            set(zplot,'xdata',t(1:ka*anim_speed),'ydata',p(3,1:ka*anim_speed))
        
        % Update trail
            %update_trail_plot( trail_pp , trail , ka  );
            
        % Update graphics
            update_graphic_plot( com_pp   , com_0   , ka );
            update_graphic_plot( axes_pp  , axes_0  , ka );
            update_graphic_plot( frame_pp , frame_0 , ka );
            update_graphic_plot( rotor_pp , rotor_0 , ka );
            update_graphic_plot( blade_pp , blade_0 , ka );
    while toc < Ta        
        pause(0.00001);
    end

end

end

