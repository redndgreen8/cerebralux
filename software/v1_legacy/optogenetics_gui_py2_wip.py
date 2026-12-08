# To change this license header, choose License Headers in Project Properties.
# To change this template file, choose Tools | Templates
# and open the template in the editor.


#simple GUI

from Tkinter import *
import Tkinter as tk
import serial
import serial.tools.list_ports
from PIL import ImageTk, Image


ports = list(serial.tools.list_ports.comports()) 
for p in ports:
    print p ()

if "Generic CDC" in p[1]: 
        print "This is an Arduino!"
        print p[0]
        arduinoData = serial.Serial(p[0],9600,timeout=0,writeTimeout=0)

#Functions
def start():
    time1 = ONtime_entry.get()
    time2 = OFFtime_entry.get()
    if is_number(time1) == True and is_number(time2) == True:
        period_frequencyOutput(time1,time2)
        print time1 + 'a'
        print time2 + 'a'
        arduinoData.write(time1 + 'a' + time2 + 'a')
 #       arduinoData.write(time2 + 'a')
        
        dialog_box.delete("1.0",END)
        dialog_box.tag_configure("center", justify='center')
        dialog_box.insert(END, "")
        
    elif time1 == "Hotline" and time2 == "Bling":      
        dialog_box.delete("1.0",END)
        dialog_box.tag_configure("center", justify='center')
        dialog_box.insert(END, "CAPSTONE GROUP F IS THE BEST","center")
        
    else:
        print "It's dangerous to go alone! Take this!"
        period_frequencyOutput("n/a","n/a")
        
        dialog_box.delete("1.0",END)
        dialog_box.tag_configure("center", justify='center')
        dialog_box.insert(END, "Error: Invalid Entries","center")

def return_start(event):
    start()

def is_number(s):
    try:
        int(s)
        return True
    except ValueError:
        return False

def period_frequency_output(input1, input2):
    if is_number(input1) == True and is_number(input2) == True:
        period = (int(input1) + int(input2)) * ( pulsetime_entry.get()/(ONtime_entry.get() + OFFtime_entry.get()) )
        frequency = 1000/float(period)
        
        period_output.delete("1.0",END)
        period_output.insert(END, period)
        
        frequency_output.delete("1.0",END)
        frequency_output.insert(END, frequency)
        
    else:
        period_output.delete("1.0",END)
        period_output.insert(END, 'n/a')
        
        frequency_output.delete("1.0",END)
        frequency_output.insert(END, 'n/a')


def stop():
    print('777a')
    arduinoData.write('777a')

#create window
root=Tk()

#modify root window
root.title("Optogenetics LED Control")

#start button
activateLED = Button(root, text="Activate LED",command=start) #this button will send command
activateLED.grid(row=1,column=0,columnspan=2)
root.bind('<Return>',return_start)

#stop button
stop = Button(root,text="STOP",command=stop) #this button will send stop signal
stop.grid(row=2,column=0,columnspan=2)

#ON time
ONtime_lbl = Label(root,text="ON time (ms):") #text box to enter on time
ONtime_lbl.grid(row=3,column=0,sticky=E,ipadx=20)

ONtime_entry = Entry(root)
ONtime_entry.grid(row=3,column=1,sticky=W)

#OFF time
OFFtime_lbl = Label(root,text="OFF time (ms):") #text box to enter off time
OFFtime_lbl.grid(row=4,column=0,sticky=E,ipadx=20)

OFFtime_entry = Entry(root)
OFFtime_entry.grid(row=4,column=1,sticky=W)

#Period output
period_lbl = Label(root,text="Period (ms):") #text box that outputs period
period_lbl.grid(row=5,column=0,sticky=E,ipadx=20)

period_output = Text(root,width=5,height=1,takefocus=0,font="Helvetica")
period_output.grid(row=5,column=1,sticky=W)

#Frequency output
frequency_lbl = Label(root,text="Frequency (Hz):") #text box that outputs 
frequency_lbl.grid(row=6,column=0,sticky=E,ipadx=20)

frequency_output = Text(root,width=5,height=1,takefocus=0,font="Helvetica")
frequency_output.grid(row=6,column=1,sticky=W)

#Dialog box
dialog_box = Text(root,width=50,height=2,font=("Helvetica", "14"))
dialog_box.grid(row=7,column=0,columnspan=2,sticky=E)

img = ImageTk.PhotoImage(Image.open("pwm-waveform.png"))
panel = tk.Label(root, image = img)
panel.grid(row=1, column=5,rowspan=10,columnspan=5,ipadx=0,ipady=20,sticky=N)

#TODO: add pulse duration option

pulsetime_lbl = Label(root,text="Pulse Duration (ms):") #text b
pulsetime_lbl.grid(row=6,column=0,sticky=E,ipadx=20)

pulsetime_entry = Entry(root)
pulsetime_entry.grid(row=6,column=1,sticky=W)


##Output Feed
def read_serial():
    while True:
        line = arduinoData.read(30)
        if len(line) == 0 or line == '\r':
            break
            
        else:
##            output_log.delete("1.0",END)
##            output_log.insert(END, line)
            print line
            
    root.after(100, readSerial)

root.after(1000, readSerial)

##readout_lbl = Label(root,text="Comments:")
##readout_lbl.grid(row=8,padx=10,pady=10)
##
##output_log = Text(root,width=5,height=1,takefocus=0)
##output_log.grid(row=8,column=1,columnspan=3)


root.mainloop()
