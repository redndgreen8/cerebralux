#simple GUI

from tkinter import *
import tkinter as tk

#create window
root=Tk()

#modify root window
root.title("Motor Control")
root.geometry("300x300")
##app=Frame(root)
##app.grid()
##label.grid()
start = Button(root, text="Start")
start.pack()
stop = Button(root,text="EMERGENCY STOP")
stop.pack()

var1=tk.IntVar(root)
var1.set('Frequency(Hz)')
choices1=['1 Hz','2 Hz','3 Hz','4 Hz','5 Hz','6 Hz','7 Hz','8 Hz','9 Hz','10 Hz','11 Hz','12 Hz','13 Hz','14 Hz','15 Hz']
option1=tk.OptionMenu(root,var1,*choices1)
option1.pack()

var2=tk.IntVar(root)
var2.set('Direction')
choices2=['clockwise','counter-clockwise']
option2=tk.OptionMenu(root,var2,*choices2)
option2.pack()


#start event loop
root.mainloop()
