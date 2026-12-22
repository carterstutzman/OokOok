import pyglet
from pyglet.window import key
from pyglet import shapes
import math,random,time,sys,os
from pyglet.gl import *
from pyglet.graphics import *
import colorsys
from pyglet.input import *



pyglet.image.Texture.default_mag_filter = pyglet.image.Texture.default_min_filter = pyglet.gl.GL_NEAREST
pyglet.gl.glEnable(pyglet.gl.GL_TEXTURE_2D)

from audio import *

screenSize = [1280,960]
centerX = int(screenSize[0]/2)
centerY = int(screenSize[1]/2)
window = pyglet.window.Window(screenSize[0], screenSize[1],resizable=True)
keys = key.KeyStateHandler()
window.push_handlers(keys)


pyglet.gl.glEnable(GL_BLEND)
pyglet.gl.glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)


glClearColor(0.5,0.5,0.5,1.0)


PAL = [[255,255,255,255],
       [255,  0,  0,255],
       [  0,255,  0,255],
       [  0,  0,255,255],
       [255,255,  0,255],
       [255,  0,255,255],
       [  0,255,255,255],
       [  0,  0,  0,255],
       ]




def BASE(STR):
    return '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ!@#$'.index(STR)

def MAKE(LIST,A=1,B=1,BLEND=0,MIR=0,SPR=0):
    global PAL
    OUT = []
    for x in range(0, len(LIST)):
        for n in range(0, B):
            for y in range(0, len(LIST[x])):
                try:
                    if MIR == 0:OUT+= PAL[BASE(LIST[len(LIST)-x-1][y])]*A
                    if MIR == 1:OUT+= PAL[BASE(LIST[len(LIST)-x-1][len(LIST[x])-y-1])]*A
                except:OUT += [0,0,0,0]*A
    for x in range(0, BLEND):
        for n in range(0, len(OUT)):
            if (n+1) % 4 != 0:
                try:OUT[n] = int((OUT[n+4]+OUT[n])/2)
                except:OUT[n] = OUT[n-4]
        for n in range(0, len(OUT)):
            if (len(OUT)-n) % 4 != 0:
                try:OUT[len(OUT)-1-n] = int((OUT[len(OUT)-1-n-4]+OUT[len(OUT)-1-n])/2)
                except:OUT[len(OUT)-1-n] = OUT[len(OUT)-1-n+4]
    A = pyglet.image.ImageData(len(LIST[0])*A, len(LIST)*B, 'RGBA', bytes(OUT))
    if SPR:
        A = pyglet.sprite.Sprite(A,x=0,y=0)
    return A

BFNT = [pyglet.image.load("./Assets/Textures/Fonts/BlackFont/"+img) for img in os.listdir("./Assets/Textures/Fonts/BlackFont")]
WFNT = [pyglet.image.load("./Assets/Textures/Fonts/WhiteFont/"+img) for img in os.listdir("./Assets/Textures/Fonts/WhiteFont")]
FNAMES = [img[:len(img)-4] for img in os.listdir("./Assets/Textures/Fonts/WhiteFont")]

def Write(STR="",x=0,y=0,scl=1.0,color=0,align="left"):
    n = 0
    N = 0
    flag = 0
    STR= STR.upper()
    while N < len(STR):

        if STR[N] != " " and STR[N] != "\n":
            try:
                if color == 1:
                    BFNT[FNAMES.index(STR[N])].blit(x+[-1,1][align != "right"]*256*scl*n - (len(STR)/2)*256*scl*(align=="center"), y-128*scl,width=256*scl,height=256*scl)
                if color == 0:
                    WFNT[FNAMES.index(STR[N])].blit(x+[-1,1][align != "right"]*256*scl*n - (len(STR)/2)*256*scl*(align=="center"),y-128*scl,width=256*scl,height=256*scl)
                
                
            except:
                pass
        if STR[N] == "\n":
            y -= 256*scl
            n = -1
        N += 1
        n += 1


def Dist2D(p1,p2):
    return math.sqrt((p1[0]-p2[0])**2 + (p1[1]-p2[1])**2)
def SignedDist2D(p1,p2):
    return (p1[0]-p2[0]) + (p1[1]-p2[1])
def Lerp(a,b,t):
    return (a + (b-a)*t)

def Lerp2D(a,b,t):
    return [Lerp(a[0],b[0],t),
            Lerp(a[1],b[1],t),
            0.0]
def Lerp3D(a,b,t):
    return [Lerp(a[0],b[0],t),
            Lerp(a[1],b[1],t),
            Lerp(a[2],b[2],t),
            ]

def ELerp(a,b,t):
    
    c4 = (2.0 * math.pi) / 3.0
    if t == 0:
        return 0*b + a
    if t == 1:
        return 1*b + a
    else:
        return (math.pow(2, -10 * t) * math.sin((t * 10 - 0.75) * c4) + 1)*b + a

def QLerp(a,b,t):
    return b - 4*b*(t-0.5)**2

def Clamp(x,a,b):
    if x < a:
        return a
    if x > b:
        return b
    return x
def CloseEnough2D(a,b,d):
    A = abs(a[0]-b[0]) <= d
    B = abs(a[1]-b[1]) <= d
    return A and B

def hsvToRgb(h,s,v):
    C = colorsys.hsv_to_rgb(h,s,v)
    return [int(C[0]*255),int(C[1]*255),int(C[2]*255)]
class Camera:
    def __init__(self):
        self.scl = 1.0
        self.pos = [0,0,0]
        self.offset = [0,0,0]
        self.locks = [0,0,0]
        self.tgt = None
        self.zoom = 1.0

        self.shakeTimer = 0.0
        self.shakeMax = 0.0
        self.shakeMag = 0.0

        self.xRange = None#[-512,512]
        self.yRange = None#[-512,512]

    def GetScreenCoords(self, pos):
        
        #if pos[2] == 0.0:
        #    pos[2] = 0.0000001
        #z = 1.0 / (pos[2]*self.zoom) if len(pos) > 2 else 1.0
        C = 0
        S = 0
        if self.shakeTimer > 0.0:
            C = math.cos(time.time()*100) * self.shakeMag*(self.shakeTimer/self.shakeMax)
            S = math.sin(time.time()*100) * self.shakeMag*(self.shakeTimer/self.shakeMax)
        

        z = 1.0
        return (
            centerX + z * (pos[0] - self.pos[0] + C) * self.scl,
            centerY + z * (pos[1] - self.pos[1] + S) * self.scl,
            0,
        )
    def Shake(self,dur=0.125,mag=10.0):
        self.shakeMax = dur
        self.shakeTimer = dur
        self.shakeMag = mag
    def SetTarget(self, tgt,off=[0,0,0]):
        self.tgt = tgt
        self.offset = off
    def Update(self, dt):
        if self.tgt != None:
            self.pos = Lerp3D(self.pos,[self.tgt.pos[0]+self.offset[0],
                                        self.tgt.pos[1]+self.offset[1],
                                        self.tgt.pos[2]+self.offset[2],
                                        ],1.0-0.001**dt)
        if self.shakeTimer >= 0.0:
            self.shakeTimer -= dt
            if self.shakeTimer <= 0.0:
                self.shakeTimer = 0.0
                self.shakeMag = 0.0
                self.shakeMax = 1.0
            
        if keys[key.BRACKETLEFT] or keys[key.BRACKETRIGHT]:
            self.scl += [-1,1][keys[key.BRACKETRIGHT]]*0.1*dt
        
        pass
            
    def Render(self,camera=None):
        pass

class Scene:
    def __init__(self, stuff=[]):
        self.stuff = stuff
        self.tick = 0
        
        
    def GetAll(self, t):
        temp = []
        for thing in self.stuff:
            if isinstance(thing, t):
                temp.append(thing)
        
        return temp
    def Remove(self,thing):
        
        del self.stuff[self.stuff.index(thing)]
    
    
    def RemoveAllType(self, TYPE):
        i = 0
        while i < len(self.stuff):
            thing = self.stuff[i]
            if (isinstance(thing,TYPE)):
                self.Remove(thing)
            else:
                i+=1
        
    def RemoveAll(self):
        self.stuff = []

    def SendToBack(self,thing):
        try:
            tgt = thing
            del self.stuff[self.stuff.index(thing)]
            self.stuff.append(tgt)
            
        except:
            pass
    def Add(self, thing, index=-1):
        
        if index != -1:
            self.stuff.insert(index, thing)
        else:
            self.stuff.append(thing)
        #self.SendToBack(player)


    def Update(self,dt):
        
        for thing in self.stuff : 
            thing.Update(dt)
        
        #player renders on top
        #self.SendToBack(player)
            
    def Render(self):
        global camera
        
        for thing in self.stuff:
            thing.Render(camera)      

class Editor:
    def __init__(self):
        self.sheet = 0
        self.palette = 0
        self.prevpos = [0,0]
        self.rpos = [0,0]
        self.window = [1,1]

        #load sheet image data
        self.sheets = [pyglet.image.load("./Editor/Spritesheets/"+path) for path in os.listdir("./Editor/Spritesheets")]
        #load palettes
        self.palettes = [pyglet.image.load("./Editor/Palettes/"+path) for path in os.listdir("./Editor/Palettes")]

        #colors
        self.primary = [0,0,0,255]
        self.secondary = [0,0,0,0]

        self.tile = None

        self.bytes = bytearray()
        self.pal_bytes = bytearray()

        self.lines = []
        self.batch = pyglet.graphics.Batch()

        self.rslide = pyglet.shapes.Rectangle(154*6+24,154*6-4-40*0,16,34,color=(255,0,0),  batch=self.batch)
        self.gslide = pyglet.shapes.Rectangle(154*6+24,154*6-4-40*1,16,34,color=(0,255,0),    batch=self.batch)
        self.bslide = pyglet.shapes.Rectangle(154*6+24,154*6-4-40*2,16,34,color=(0,0,255),    batch=self.batch)
        self.aslide = pyglet.shapes.Rectangle(154*6+24,154*6-4-40*3,16,34,color=(192,192,192),batch=self.batch)
        self.col_index = 0
        

        self.LoadSheet(0)
        self.LoadTile([0,0],self.window)
        self.SelectColor(0,0,True)

    def GenLines(self):
        mul = 154/64*2
        siz = 154
        self.lines = [
            pyglet.shapes.Line(x=10 + self.pos[0]*mul*8, y=10 + self.pos[1]*mul*8,
                               x2=10 + self.pos[0]*mul*8 + self.window[0]*8*mul, y2=10 + self.pos[1]*mul*8,
                               thickness=4, batch=self.batch),
            pyglet.shapes.Line(x=10 + self.pos[0]*mul*8, y=10 + self.pos[1]*mul*8,
                               x2=10 + self.pos[0]*mul*8, y2=10 + self.pos[1]*mul*8 + self.window[1]*8*mul,
                               thickness=4, batch=self.batch),
            
            pyglet.shapes.Line(x=10 + self.pos[0]*mul*8 + self.window[0]*8*mul, y=10 + self.pos[1]*mul*8 + self.window[1]*8*mul,
                               x2=10 + self.pos[0]*mul*8 + self.window[0]*8*mul, y2=10 + self.pos[1]*mul*8,
                               thickness=4, batch=self.batch),
            pyglet.shapes.Line(x=10 + self.pos[0]*mul*8 + self.window[0]*8*mul, y=10 + self.pos[1]*mul*8 + self.window[1]*8*mul,
                               x2=10 + self.pos[0]*mul*8, y2=10 + self.pos[1]*mul*8 + self.window[1]*8*mul,
                               thickness=4, batch=self.batch),

            #The color highlights
            #self.palettes[self.palette].blit(8+siz*2+8, siz*5+28, width=siz*4, height=siz*1)
            pyglet.shapes.Line( x=8+siz*2+8 + (self.col_index%8)*77, y=siz*5+28 + (self.col_index//8)*77,
                               x2=8+siz*2+8 + (self.col_index%8)*77, y2=siz*5+28+77 + (self.col_index//8)*77,
                               thickness=4, batch=self.batch),

            pyglet.shapes.Line( x=8+siz*2+8+77 + (self.col_index%8)*77, y=siz*5+28 + (self.col_index//8)*77,
                               x2=8+siz*2+8+77 + (self.col_index%8)*77, y2=siz*5+28+77 + (self.col_index//8)*77,
                               thickness=4, batch=self.batch),

            pyglet.shapes.Line( x=8+siz*2+8 + (self.col_index%8)*77, y=siz*5+28+77 + (self.col_index//8)*77,
                                x2=8+siz*2+8+77 + (self.col_index%8)*77, y2=siz*5+28+77 + (self.col_index//8)*77,
                                thickness=4, batch=self.batch),
            pyglet.shapes.Line( x=8+siz*2+8 + (self.col_index%8)*77, y=siz*5+28 + (self.col_index//8)*77,
                               x2=8+siz*2+8+77 + (self.col_index%8)*77, y2=siz*5+28 + (self.col_index//8)*77,
                               thickness=4, batch=self.batch),

        ]
    def SetLineColor(self):
        COL = hsvToRgb(time.time()*0.5, 1.0,1.0)
        for line in self.lines:
            line.color=COL
            


    def LoadTile(self, pos=[0, 0], window=[1, 1]):
        self.pos = [int(round(pos[0])),int(round(pos[1]))]

        self.window = window
        self.tile = self.sheets[self.sheet].get_region(
            self.pos[0] * 8, self.pos[1] * 8,
            self.window[0] * 8, self.window[1] * 8
        )
        self.GenLines()

    def LoadSheet(self, num=0):
        self.sheet = num
        self.img_data = self.sheets[self.sheet].get_image_data()
        self.pitch = self.img_data.width * 4
        self.bytes = bytearray(self.img_data.get_bytes("RGBA", self.pitch))

        self.palette = num
        self.pal_img_data = self.palettes[self.palette].get_image_data()
        self.pal_pitch = self.pal_img_data.width * 4
        self.pal_bytes = bytearray(self.pal_img_data.get_bytes("RGBA",self.pal_pitch))

    def EditPixel(self, x=0, y=0, col=[255, 255, 255, 255]):
        idx = (self.rpos[1] + y) * self.pitch + (self.rpos[0] + x) * 4
        self.bytes[idx:idx + len(col)] = bytes(col)
        
        self.img_data.set_bytes("RGBA", self.pitch, bytes(self.bytes))
        self.sheets[self.sheet] = self.img_data.get_texture()
        self.LoadTile(self.pos, self.window)
    def SelectColor(self,x=0,y=0,primary=True):
        idx = (y)*(self.pal_pitch) + (x) * 4
        old_col = list(self.pal_bytes[idx:idx+4])
        #if primary:
        n = x + 8*y
        self.col_index = n
        self.primary = old_col
        #else:
        #    self.secondary = old_col    
        self.GenLines()
        self.rslide.width = 2+old_col[0]*0.63
        self.gslide.width = 2+old_col[1]*0.63
        self.bslide.width = 2+old_col[2]*0.63
        self.aslide.width = 2+old_col[3]*0.63
        
        
    def EditPalette(self,x=0,y=0, col=[255,255,255,255]):
        idx = (y)*(self.pal_pitch) + (x) * 4
        
        old_col = list(self.pal_bytes[idx:idx+len(col)])
        

        self.pal_bytes[idx:idx+len(col)] = bytes(col)
        flag = False
        for n in range(0, len(self.bytes), 4):
            #print(self.bytes[n:n+4],old_col)
            if self.bytes[n:n+4] == bytes(old_col):
                self.bytes[n:n+4] = bytes(col)
                flag = True
        if flag:
            self.LoadTile(self.pos,self.window)
        
        self.img_data.set_bytes("RGBA", self.pitch, bytes(self.bytes))
        self.sheets[self.sheet] = self.img_data.get_texture()

        self.pal_img_data.set_bytes("RGBA",self.pal_pitch,bytes(self.pal_bytes))
        self.palettes[self.palette] = self.pal_img_data.get_texture()
        #self.LoadTile(self.pos, self.window)
    
    def EditPaletteN(self):
        x = self.col_index%8
        y = self.col_index//8
        self.EditPalette(x,y,self.primary)
        self.rslide.width = 2+self.primary[0]*0.63
        self.gslide.width = 2+self.primary[1]*0.63
        self.bslide.width = 2+self.primary[2]*0.63
        self.aslide.width = 2+self.primary[3]*0.63

    def Update(self,dt):
        #motion
        if not keys[key.LCTRL]:
            if keys[key.W] or keys[key.S]:
                self.pos[1] += [-1,1][keys[key.W]] * dt * 4*(1+keys[key.LSHIFT])
            if keys[key.A] or keys[key.D]:
                self.pos[0] += [-1,1][keys[key.D]] * dt * 4*(1+keys[key.LSHIFT])

            self.pos[0] = Clamp(self.pos[0], 0, 8-self.window[0])
            self.pos[1] = Clamp(self.pos[1], 0, 8-self.window[1])
            
            if [round(self.pos[0]),
                round(self.pos[1])] != self.prevpos:
                
                self.LoadTile([round(self.pos[0]),
                            round(self.pos[1])],self.window)

            self.prevpos = [round(self.pos[0]),round(self.pos[1])]

        #saving
        if keys[key.LCTRL] and keys[key.S]:
            self.sheets[self.sheet].save("./Editor/Spritesheets/sheet"+str(self.sheet)+".png")
            self.palettes[self.palette].save("./Editor/Palettes/palette"+str(self.palette)+".png")
            

    def Render(self,camera=None):
        #sheets alongside
        n = 0
        siz = 154
        mul = 154/64
        for sheet in self.sheets:
            pyglet.gl.glEnable(GL_BLEND)
            pyglet.gl.glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            self.sheets[n].blit(8+(siz+4)*(n//4),
                                siz*2+16+(siz+4)*(n%4),width=siz,height=siz)
            n += 1
        pyglet.gl.glEnable(GL_BLEND)
        pyglet.gl.glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        self.sheets[self.sheet].blit(8,8,width=siz*2+4,height=siz*2+4)

        
        #tile (window)
        if self.tile != None:
            pyglet.gl.glEnable(GL_BLEND)
            pyglet.gl.glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            self.tile.blit(8+siz*2+8,8,width=siz*5+4*4,height=siz*5+4*4)
            self.palettes[self.palette].blit(8+siz*2+8, siz*5+28, width=siz*4, height=siz*1)

        self.SetLineColor()
        self.batch.draw()

#audioSys = Drippy(channels=24,voiceChats=1)

@window.event
def on_mouse_scroll(x,y,dx,dy):
    editor.window[0] += dy
    editor.window[1] += dy

    editor.window[0] = int(Clamp(editor.window[0],1,8))
    editor.window[1] = int(Clamp(editor.window[1],1,8))

    editor.LoadTile(editor.pos, editor.window)
    

@window.event
def on_mouse_press(X,Y,btn,mod):
    global player
    x = X
    y = Y
    if 8 <= x <= 8+154*2 and 8 <= y <= 8+154*2: # move window
        x-=8
        x /= 154*2
        y -=8
        y /= 154*2

        editor.pos = [int(x*8),int(y*8)]
    elif 8 <= x <= 8+154*2 and 8+154*2+4 <= y <= 8+154*2+4 + 154*4+12:
        x -= 8
        x /= 154
        y -= 8+154*2+4
        y /= (154*4+12)*0.25
        n = int(y)+int(x)*4
        n = Clamp(n, 0, 7)
        #print(x,y,n)
        editor.LoadSheet(n)
        editor.LoadTile(editor.pos,editor.window)
        
    elif 8+154*2+8 <= x <= 8+154*2+8 + 154*5+12 and 8 <= y <= 8+154*5+16:
        x -= 8+154*2+8
        x /= (154*5+16)
        
        y -= 8
        y /= (154*5+16)
        
        editor.pos = [round(editor.pos[0]),round(editor.pos[1])]
              
        editor.EditPixel(int(editor.pos[0]*8+x*(editor.window[0]*8)),
                         int(editor.pos[1]*8+y*(editor.window[1]*8)),
                         col=[editor.primary,editor.secondary][btn==4]
        )

    #pallette color selector
    elif 8+154*2+8 <= x <= 8+154*2+8 + 154*4 and 154*5+4*4 <= y <= 154*5+4*4+154 +4*4:
        x -= 8+154*2+8
        x /= (154*4)

        y -= 154*5+4*4+4*4
        y /= (154)

        #editor.EditPalette(int(x*8), int(y*2),col=[0,0,0,255])
        editor.SelectColor(int(x*8), int(y*2),btn!=4)

    elif 8+154*6+8 <= x <= 8+154*6+8 + 154*1 and 154*5+4*4 <= y <= 154*5+4*4+154+4*4:
        x -= 8+154*6+8
        x /= 154*1

        y -= 154*5+4*4+4*4
        y /= 154

        chan = Clamp(int(y*4),0,3)

        editor.primary[3-chan] = int(Clamp(x*255,0,255))
        editor.EditPaletteN()
        editor.GenLines()
        
@window.event
def on_mouse_drag(x,y,dx,dy,btn,mod):
    on_mouse_press(x,y,btn,mod)
@window.event
def on_resize(w,h):
    
    global screenSize,centerX,centerY,camera
    screenSize = [w,h]
    centerX = screenSize[0]//2
    centerY = screenSize[1]//2
    
shouldClose = False
@window.event
def on_close():
    global shouldClose
    shouldClose = True

@window.event
def on_draw():
    global frontBatch,backBatch
    window.clear()
    scene.Render()



camera = Camera()
editor = Editor()

scene = Scene(
    [
    camera,
    editor,
    ]
) 

window.set_vsync(True)

FPS = []
t = time.time()
pressed = False

PREV = [False for n in range(0, 24)]
PREV2 = [False for n in range(0, 24)]


picked = False

network = None
def update(dt):
    global pressed, picked, network
    scene.Update(dt*[1.0,0.1][keys[key.N]])
    
    if shouldClose:
        window.close()
        sys.exit()

pyglet.clock.schedule(update)
pyglet.app.run()
