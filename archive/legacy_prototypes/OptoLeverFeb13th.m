clear all;
%Brings up dialogue box to allow user to input the variables
%After dialogue box, program initiates several variables that are used
%later to execute the program, including creating the bluetooth and arduino
%objects, and creating arrays that are used to store data that is later
%used to make the plot. These variables also include several "timer"
%objects. For example, the dialogue box allows the user to input how long
%they want the program to run for. This works by initiating a timer that
%after the specified time, changes the variable "program" to false. In the
%main body of the program, when the variable "progam" is false, the loop
%breaks and the program terminates.
prompt={'Enter the frequency (Hz):','Enter the pulse duration (s):','Enter the number of lever inputs:','Enter delay time (s):', 'Enter refractory time (s):', 'Enter frequency incrementation (Hz):', 'Enter pulse duration incrementation (s):','Enter lever input incrementation:', ' Enter delay time incrementation (s):', 'Enter refractory time incrementation (s):','Enter time between changes (s):','Enter number of activations before changes (s):', 'Enter total program runtime (s):'};
title='Optoprobe Pulse'; 
answer=inputdlg(prompt,title);
frequency = str2num(answer{1}); 
time = str2num(answer{2});
lever = str2num(answer{3});
delay = str2num(answer{4});
cooldown = str2num(answer{5});
newfrequency = str2num(answer{6});
newtime = str2num(answer{7});
newlever = str2num(answer{8});
newdelay = str2num(answer{9});
newcooldown = str2num(answer{10});
change = str2num(answer{11});
change2 = str2num(answer{12});
programruntime = str2num(answer{13});
check = true;
datacheck = false;
button = true;
timechangecheck = true;
clock = timer('TimerFcn', 'frequency = frequency + newfrequency; time = time + newtime; lever = lever + newlever; delay = delay + newdelay; cooldown = cooldown + newcooldown; timechangecheck = true;','StartDelay',change);
cool = timer ('TimerFcn', 'check = true;', 'StartDelay', cooldown);
buttoncool = timer ('TimerFcn', 'button = true;', 'StartDelay', 0.3);
programoff = timer ('TimerFcn', 'program = false;', 'StartDelay', programruntime);
a = arduino ('com3','uno');
b = Bluetooth('HC-06',1);
fopen(b)
count = 0;
oldinput = 1;
activation = 0;
program = true;
%plotarray records the time of events
%plotarraytype records the type of event, for example if plotarraytype(3) =
%1, that means that the third event is of type 1 indicating that it is a
%lever press.
plotarray = zeros (1,10000);
plotarraytype = zeros (1,10000);
overallcount = 0;
overallpulse = 0;
squarewave = 0;
lighton = 0;
lightoff = 0;
lightdif = 0;
pulsestart = 0;
pulseoff = 0;
buttontime1 = 0;
buttontime2 = 0;
buttonnumber = 0;
buttontimedif = 0;
refractorycount = 0;
refractorycount2 = 0;
refractoryaverage = zeros (1,10000);
actualfrequency = zeros (1,100);
buttonaverage = zeros (1,100);
actualpulse = zeros (1,100);
refractorypressperpulse = zeros (1,100);
refractoryperpulse = 0;
start (programoff);
% "tstartloop" sets the time that the program starts so that during the
% execution of the program, "toc(tstartloop)" can be used to record the
% exact time of an event relative to this starting point.
tstartloop = tic;

%This is the main body of the program. Note that the main loop is set to
%run for 100000 times (but it will break at the time the user
%specifies). This should be enough for any practical purposes, but you
%might want to increase the "100000" if you want very long experiments.
for i = 1:100000
    %program run time
    if(program == false)
        break
    end
    %time incrementation (timer starts and increments parameters)
    if (change > 0 && timechangecheck == true)
    start (clock);
    timechangecheck = false;
    end
    %# of activations incrementation (parameters are incremented by number of activations)
    if (activation == change2 && change2 ~= 0)
        frequency = frequency + newfrequency;
        time = time + newtime;
        lever = lever + newlever;
        delay = delay + newdelay;
        cooldown = cooldown + newcooldown;
        activation = 0;
    end
    %data recording (program does calculations and records data into array)
    if (datacheck == true)
        actualfrequency (overallpulse) = 1/(2*(lightdif/squarewave));
        actualpulse (overallpulse) = pulseoff - pulsestart;
        buttonaverage (overallpulse) = buttontimedif/buttonnumber;
        lighton = 0;
        lightoff = 0;
        lightdif = 0;
        squarewave = 0;
        pulseoff = 0;
        pulsestart = 0;
        buttontimedif = 0;
        buttonnumber = 0;
        buttontime1 = 0;
        buttontime2 = 0;
        datacheck = false;
    end
    % read pressure sensor (and records time of events; note that after a
    % lever press, an extra event is recorded. this is an approximation
    % used to characterize the end of the lever press. Together, both the
    % beginning and end of th lever press is needed to plot the lever press
    % in the summary plot at the end).
    input = readVoltage (a,2)
    if (input > 0.001) && (oldinput <= 0) && (check == true) && (button == true)
        count = count + 1
        buttonnumber = buttonnumber + 1;
        buttontime1 = toc(tstartloop);
        if (buttontime2 > 0)
            buttontimedif = buttontimedif + (buttontime1 - buttontime2);
        end
        buttontime2 = toc(tstartloop); 
        overallcount = overallcount + 1;
        plotarray(overallcount) = toc(tstartloop);
        plotarraytype(overallcount) = 1;
        plotarray(overallcount + 1) = plotarray(overallcount) + 0.05;
        plotarraytype(overallcount + 1) = 2;
        overallcount = overallcount + 1;
        button = false;
        start (buttoncool);
    end
    %refractorycount (the same as above, but now these events are
    %characterized differently if the refractory period is initiated).
    if (input > 0.001) && (oldinput <= 0) && (check == false) && (button == true)
        refractorycount = refractorycount + 1;
        overallcount = overallcount + 1;
        plotarray(overallcount) = toc(tstartloop);
        plotarraytype(overallcount) = 5;
        plotarray(overallcount + 1) = plotarray(overallcount) + 0.05;
        plotarraytype(overallcount + 1) = 6;
        overallcount = overallcount + 1;
        button = false;
        start (buttoncool);
    end
    oldinput = input;
    if (count >= lever)
        count = 0;
        activation = activation + 1;
        refractorycount2 = refractorycount2 + 1;
        f1 = 1/frequency;
        f2 = f1/2;
        t = frequency * time;
        refractoryaverage(i) = refractorycount;
        if (refractorycount2 > 1)
            refractorypressperpulse(refractorycount2 - 1) = refractorycount;
        end
        refractorycount = 0;
        pause (delay);
        pulsestart = toc(tstartloop);
        % this is the part of the loop that causes the actual light pulse.
        % it is a new loop that sends the appropriate bluetooth signal to
        % turn on the light, pauses for the amount of time required to
        % create the specified frequency, and then sends the bluetooth
        % signal to turn off the light. this repeats until the entire thing
        % lasts for the specified pulse duration. Note that plenty of data
        % is recorded here for plot.
   for i = 1:t
      fwrite(b,'a');
      overallcount = overallcount + 1;
      plotarray(overallcount) = toc(tstartloop);
      plotarraytype(overallcount) = 3;
      lighton = toc(tstartloop);
      pause(f2);
      fwrite(b,'b');
      overallcount = overallcount + 1;
      plotarray(overallcount) = toc(tstartloop);
      plotarraytype(overallcount) = 4;
      lightoff = toc(tstartloop);
      pause(f2);
      squarewave = squarewave + 1;
      lightdif = lightdif + (lightoff - lighton);
   end
   pulseoff = toc (tstartloop); 
   fwrite(b,'b');
   overallpulse = overallpulse + 1;
   datacheck = true;
   check = false;
   start (cool);
    end 
end
fwrite(b,'b');
fclose(b);
delete (clock);
delete (cool);
delete (buttoncool);
%The above is the end of the program
%Below analyzes the data in the arrays to make the experimental plot. It
%essentially runs loop and uses this to write several piecewise functions
%that summarize the experiment. Plot type 1 = lever press. Plot type 2 =
%end of lever press. Plot type 3 = light on. Plot type 4 = light off. Plot
%type 5 = refractory lever press. Plot type 6 = end of refractory lever
%press.
t= 0:0.001:programruntime;
c(0<=t & t<= plotarray(1)) = 0;
for i = 1:overallcount - 2 
    if(plotarraytype(i) == 1)
       c(plotarray(i) < t & t<= plotarray(i+1)) = 3;
    end
    if(plotarraytype(i) == 2 && plotarraytype(i+1) == 1)
        c(plotarray(i) < t & t<= plotarray(i+1)) = 0;
    end
    if(plotarraytype(i) == 3)
        c(plotarray(i) <t & t<= plotarray(i+1)) = 1;
    end
    if(plotarraytype(i) == 4)
        c(plotarray(i) < t & t <= plotarray(i+1)) = 0;
    end
    if(plotarraytype(i) == 5)
        c(plotarray(i) < t & t<= plotarray(i+1)) = 2;
    end
    if(plotarraytype(i) == 6 && plotarraytype(i+1) == 5)
        c(plotarray(i) < t & t<= plotarray(i+1)) = 0;
    end
end
t = linspace(0,programruntime,length(c));
plot(t,c,'k'); 
axis([0 30 0 5])
%uses the recorded data to calculate some experimental data such as average
%time between presses, average number of refractory presses, etc.
between = zeros(1,10000);
averagecount = 0;
for i = 1:9000
    if (plotarraytype(i) == 1 && plotarraytype(i+1) == 2 && plotarraytype (i+2) == 1)
        between(i) = plotarray(i+2) - plotarray(i);
    end
end
for i = 1:9000
    if (between(i) ~= 0)
        averagecount = averagecount + 1;
    end
end
for i = 1:10000
    if (refractoryaverage(i) ~= 0)
        refractoryperpulse = refractoryperpulse + 1;
    end
end       
average = sum(between)/averagecount;
refaverage = sum(refractoryaverage)/refractoryperpulse;
%writes experimental data to an Excel spreadsheet titled "xltest.xlsx"
xlswrite('xltest.xlsx',buttonaverage,1,'B2')
xlswrite('xltest.xlsx',actualfrequency,1, 'B3')
xlswrite('xltest.xlsx',actualpulse,1,'B4')
xlswrite('xltest.xlsx',refractorypressperpulse,1,'B5')
xlswrite('xltest.xlsx',plotarray,2,'B1')
xlswrite('xltest.xlsx',plotarraytype,2,'B2')