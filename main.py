import pyglet
from pyglet.window import key
from pyglet import shapes
import math,time,sys,os,random
from pyglet.gl import *
from pyglet.graphics import *
import colorsys
from pyglet.input import *
from networking import *
import pyperclip

pyglet.image.Texture.default_mag_filter = pyglet.image.Texture.default_min_filter = pyglet.gl.GL_NEAREST
pyglet.gl.glEnable(pyglet.gl.GL_TEXTURE_2D)

from audio import *

screenSize = [960,540]
centerX = int(screenSize[0]/2)
centerY = int(screenSize[1]/2)
window = pyglet.window.Window(screenSize[0], screenSize[1],resizable=True)
keys = key.KeyStateHandler()
window.push_handlers(keys)




glClearColor(0.0,0.5,0.75,1.0)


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
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    n = 0
    N = 0
    flag = 0
    STR= STR.upper()
    while N < len(STR):
        try:
            if STR[N] != " " and STR[N] != "\n":
                if color == 1:
                    BFNT[FNAMES.index(STR[N])].blit(x+[-1,1][align != "right"]*256*scl*n - (len(STR)/2)*256*scl*(align=="center"), y-128*scl,width=256*scl,height=256*scl)
                if color == 0:
                    WFNT[FNAMES.index(STR[N])].blit(x+[-1,1][align != "right"]*256*scl*n - (len(STR)/2)*256*scl*(align=="center"),y-128*scl,width=256*scl,height=256*scl)
                
                
            
            if STR[N] == "\n":
                y -= 256*scl
                n = -1
        except:
            pass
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
        self.scl = 0.5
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
            self.scl += [-1,1][keys[key.BRACKETRIGHT]]*1.0*dt
        
        pass
            
    def Render(self,camera=None):
        pass

class Scene:
    def __init__(self, stuff=[]):
        self.stuff = stuff
        self.tick = 0
        
    def GetByUsername(self, uname=""):
        for thing in self.stuff:
            if hasattr(thing, "uname") and thing.uname == uname:
                return thing  
        return None #nothing by that name      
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

audioSys = Drippy(channels=24,voiceChats=8)
audioSys.HandleMessage("LOAD ./Assets/SFX/discordOOKS/ook0.wav ook0 0")
audioSys.HandleMessage("LOAD ./Assets/BGM/ookBGM.wav bgm0 1")
audioSys.PlaySample("bgm0",0,1.0,0.0,0.0)


class NetworkWrapper:
    def __init__(self,host=False):
        self.host = host
        self.server = None
        self.client = Client("",packet_parser=self.client_parser)
        if host:
            #if this player is the host
            self.server = Server("(Server)",self.server_parser)
            
        self.state = "ENTER_NAME"
        self.clientCode = self.client.CODE
        self.serverCode = ""
        if host:
            self.serverCode = self.server.CODE
            local_server_port = self.server.socket.getsockname()[1]
            self.client.serv = ("127.0.0.1", local_server_port)
            self.server.peers.append(("127.0.0.1",
                                      local_server_port))

    

        self.usernames = []
        self.user_ids = {}

        self.keys = [keys[key.A],keys[key.B],keys[key.C],keys[key.D],keys[key.E],
                     keys[key.F],keys[key.G],keys[key.H],keys[key.I],keys[key.J],
                     keys[key.K],keys[key.L],keys[key.M],keys[key.N],keys[key.O],
                     keys[key.P],keys[key.Q],keys[key.R],keys[key.S],keys[key.T],
                     keys[key.U],keys[key.V],keys[key.W],keys[key.X],keys[key.Y],
                     keys[key.Z],keys[key.SPACE],keys[key.BACKSPACE],keys[key.ENTER]]
        
        self.prev = self.keys[:]
                     
        self.burstTimer = 0.0
                     
        #graphic
    def client_parser(self,addr, data):
        #print(str(data,"utf-8"))
        p_type = data[0]
        if p_type == 0x00:
            pass#keep alive
        elif p_type == 0x01:
            serv_p_id = data[1]
            data_s = data[2:]
            data_s = str(data_s,"utf-8")
            args = data_s.split(" ")

            if args[0] == "PLAY_UPDATE":
                #print("I AM",self.client.uname, args)
                THING = game.scene.GetByUsername(args[1])
                if THING:
                    #print(THING.uname, self.client.uname)
                    THING.PlayerUpdate(newpos=[float(args[2]),float(args[3]),0.0],DIR=int(args[4]),frame=int(args[5]))
                    #THING.pos[0] = float(args[2])
                    #THING.pos[1] = float(args[3])

            pass#game packet
        elif p_type == 0x02:
            user_id = data[1]
            data_s = data[2:]
            sound = (np.frombuffer(data_s, dtype="<i2").astype(np.float32) / 32767.0).tolist()
            audioSys.voiceChats[user_id].AddChunk(sound)
            pass##voice frames
        elif p_type == 0x03:
            pass#handshake

        elif p_type == 0x04:#server message
            data_s = data[1:]
            self.ProcessServerMessage(str(data_s,"utf-8"))

        elif p_type == 0x05:#important message received, handled by client earlier
            pass

    def server_parser(self,addr, data):
        pass

    def Exit(self):
        for n in range(0, 16):
            self.client.SendImportant(0xff,True,DAT=self.client.uname)

    def ProcessServerMessage(self, STR):
        data = STR.split(" ")
        if data[0] == "USERNAME_TABLE":
            OLD_USERNAMES = self.usernames[:]
            self.usernames.clear()
            self.user_ids.clear()
            data_s = data[1:] #discard the header
            for n in range(0, len(data_s),2):
                self.usernames.append(data_s[n])
                self.user_ids[data_s[n]] = int(data_s[n+1])
                if data_s[n] not in OLD_USERNAMES:
                    #new player is here, need to add him
                    if data_s[n] == self.client.uname:
                        print("PLAYER : ", data_s[n])
                        P = Player([0,0,0],uname=data_s[n])
                        camera.SetTarget(P)
                    else:
                        print("PROXY : ", data_s[n])
                        P = Proxy([0,0,0], uname=data_s[n])
                        
                    game.scene.Add(P)

    def Send(self,p_type=0x01, isStr=True, DAT=""):#Send to the main server
        if self.client.connected and not self.client.connecting:
            self.client.Send(p_type, isStr, DAT)
    
    def SendImportant(self,p_type=0x01, isStr=True, DAT=b"\0x01"):#Send to the main server, important
        if self.client.connected and not self.client.connecting:
            self.client.SendImportant(p_type,isStr,DAT)


    def Update(self,dt):
        if self.server:
            self.server.Update(dt)
        self.client.Update(dt)
        if self.state == "ENTER_NAME":
            self.keys = [keys[key.A],keys[key.B],keys[key.C],keys[key.D],keys[key.E],
                         keys[key.F],keys[key.G],keys[key.H],keys[key.I],keys[key.J],
                         keys[key.K],keys[key.L],keys[key.M],keys[key.N],keys[key.O],
                         keys[key.P],keys[key.Q],keys[key.R],keys[key.S],keys[key.T],
                         keys[key.U],keys[key.V],keys[key.W],keys[key.X],keys[key.Y],
                         keys[key.Z],keys[key.SPACE],keys[key.BACKSPACE],keys[key.ENTER]]
            if 1 in self.keys:

                K = self.keys.index(1)
                
                if self.prev[K] == 0:
                    if K <= 26:
                        self.client.uname += "abcdefghijklmnopqrstuvwxyz_"[K]
                    if K == 27:
                        self.client.uname = self.client.uname[0:len(self.client.uname)-1]
                    if K == 28 and self.client.uname != "":
                        self.state = "ENTER_CODES"
                        if self.host:
                            local_client_port = self.client.socket.getsockname()[1]
                            self.server.AddUser(self.client.uname, ("127.0.0.1", local_client_port))
                            self.client.connecting = False
                            self.client.connected = True
            self.prev = self.keys[:]
        if self.state == "ENTER_CODES":
            if keys[key.LCTRL] and keys[key.V] and self.host == False:
                self.serverCode = pyperclip.paste()
                self.client.ConnectToServer(self.serverCode)

            if keys[key.LCTRL] and keys[key.V] and self.host:
                #temporary connecting... Name
                codes = pyperclip.paste().split("\n")
                for code in codes:
                    self.server.AddNewUser(code)

            if keys[key.LCTRL] and keys[key.C]:
                if not self.host:
                    pyperclip.copy(self.clientCode)
                else:
                    pyperclip.copy(self.serverCode)

            if not self.host and self.client.connected:
                self.state = "STANDBY"
            
        if self.state == "STANDBY":
            pass

    def Render(self,camera=None):
        Write("i am "+["the host","a client"][not self.host], 16,screenSize[1]-24,scl=0.06,align="left")
        if self.state == "ENTER_NAME":
            Write("enter your username",16,screenSize[1]-48,0.06,align="left")

        Write(self.client.uname,16,screenSize[1]-72+24*(self.state!="ENTER_NAME"),0.06,align="left")

        if self.state == "ENTER_CODES":
            if not self.host:
                Write("your code is "+self.clientCode, 16,screenSize[1]-72,scl=0.06,align="left")
            Write("server code is "+self.serverCode,     16,screenSize[1]-96+24*self.host,scl=0.06,align="left")
        
        #if self.usernames != []:
        #    n = 0
        #    radOff = (2*math.pi/len(self.usernames))
        #    for peer in self.usernames:
        #        C = math.cos(n*radOff+time.time())
        #        S = math.sin(n*radOff+time.time())
        #        VOICE = 0.0
        #        if self.usernames != []:
        #            VOICE = audioSys.voiceChats[self.user_ids[peer]].GetAmplitude()*1.0
        #        Write(peer, centerX+C*128, centerY-128+128*S,scl=0.1+VOICE,align="center")
        #        n += 1

class Game:
    def __init__(self):
        self.scene = Scene([])

    def Sync(self):#only host can call this, update state of all things in world
        pass
    def SyncPlayers(self):#only host can call this, update state of all players?
        
        pass

    def Update(self,dt):
        self.scene.Update(dt)

    def Render(self):
        self.scene.Render()


class World:
    def __init__(self):
        self.width = 128
        
        self.layers = [[[0 for n in range(0,4)] for n in range(0, self.width)],
                       [[0 for n in range(0,4)] for n in range(0, self.width)],
        ]
                       
                       
        self.batches = [pyglet.graphics.Batch() for n in range(0,5)]
        
        self.lines = []
        self.sprs = [pyglet.sprite.Sprite(img=SHEETS[1],x=0,y=0,batch=self.batches[1+(n%4)]) for n in range(0, (self.width-1)*4)]

        self.lineAlready = False
        #self.Brownian()#temp
        self.Load()

    def Load(self,path="./Assets/Worlds/world1.txt"):
        f = open(path,"r")
        data = f.read().split("\n")
        print(data)
        NUMS = []
        for line in data:
            nums = line.split(",")
            nums = nums[0:(len(nums)-1)]
            nums = [int(nums[x]) for x in range(0, len(nums))]
            NUMS.append(nums)        
        X = 0
        Y = 0
        Z = 0
        A = 0

        for n in range(1, self.width):
            self.layers[0][n][0] = X
            self.layers[0][n][1] = Y
            self.layers[0][n][2] = Z
            self.layers[0][n][3] = A

            delt = [NUMS[0][n-1],NUMS[1][n-1],NUMS[2][n-1],NUMS[3][n-1]]

            X += delt[0]
            Y += delt[1]
            Z += delt[2]
            A += delt[3]
            if X < 0:
                X = 0
            if Y < 0:
                Y = 0
            if Z < 0:
                Z = 0
            if A < 0:
                A = 0

        #for n in range(1, self.width):
        #    for y in range(0, len(self.layers[0][n])):
        #        if abs(self.layers[0][n][y]-self.layers[0][n-1][y]) > 1:
        #            print("DELTAOFF",n,y)
        
        
    def Build(self, POS, DIR=1,LAY=0):
        index_r = round((POS[0]-0.0)/128)
        index_i = int((POS[0]-0.0)/128.0)
        self.layers[0][index_i][LAY] += DIR

    def GetHeight(self, POS, layer=0, jump=False):


        index = (POS[0]-0.0)/128.0
        height = POS[1]/128.0
        
        BASE = 0

        LAY = 0
        if 0 <= index < self.width-1:

            B = 0
            for n in range(0, len(self.layers[0][int(index)])):
                if n > layer and not jump:
                    break
                H = Lerp(self.layers[0][int(index)][n], self.layers[0][int(index)+1][n], index-int(index))*128
                if n > layer and (H <= 0 or BASE+H > POS[1]+16.0):
                    break
                elif n > 0 and BASE+H > POS[1]+2.0:
                    break
                BASE += H
                if n == 0 or H > 0:
                    LAY = n                
                
        elif index < 0:
            BASE =  self.layers[0][0][0]*128
            LAY = 0        
        elif index >= self.width-1:
            BASE = self.layers[0][self.width-1][0]*128
            LAY = 0
        return BASE,LAY
        
    def GenLines(self):
        for n in range(0, (self.width)-1):
            H1 = 0
            H2 = 0
            for y in range(0, len(self.layers[0][n])):
                prev_H1 = H1
                prev_H2 = H2
                H1 += self.layers[0][n][y]
                H2 += self.layers[0][n+1][y]
                P1 = camera.GetScreenCoords([n*128,       H1 * 128, 0])
                P2 = camera.GetScreenCoords([(n+1)*128,   H2 * 128, 0])
                #bottom
                B1 = camera.GetScreenCoords([n*128,       prev_H1 * 128, 0])
                B2 = camera.GetScreenCoords([(n+1)*128,   prev_H2 * 128, 0])
                                
                if not self.lineAlready:
                    self.lines.append(pyglet.shapes.Line(x=P1[0],y=P1[1],
                                                         x2=P2[0],y2=P2[1],
                                                         thickness=4.0,color=(0,0,0),batch=self.batches[0]))

                if self.lineAlready:
                    self.lines[n*4+y].x = P1[0]
                    self.lines[n*4+y].y = P1[1]
                    self.lines[n*4+y].x2 = P2[0]
                    self.lines[n*4+y].y2 = P2[1]

                #sprite adjustments

                if y < 2:
                    W = P2[0]-P1[0]
                    
                    DIF = H2-H1
                    BOT_DIF = [prev_H2-prev_H1, DIF][y==0]
                    v_left = [(P1[1]-B1[1])/W, 16][y==0]
                    v_right = [(P2[1]-B2[1])/W, 16][y==0]
                    

                    
                    u0 = y*0.5
                    u1 = u0+0.5

                    self.sprs[n*4+y]._vertex_list.position[:] = [P1[0], [B1[1],P1[1]-W*16][y==0], 0.0,
                                                                 P2[0], [B2[1],P2[1]-W*16][y==0], 0.0,
                                                                 P2[0], P2[1], 0.0,
                                                                 P1[0], P1[1], 0.0]
                    self.sprs[n*4+y]._vertex_list.tex_coords[:] = [u0, 0.0, 0.0,
                                                                   u1, 0.0+BOT_DIF, 0.0,
                                                                   u1, v_right+BOT_DIF,0.0,
                                                                   u0, v_left, 0.0,]
                else:
                    self.sprs[n*4+y].visible = False                    

        self.lineAlready = True
    def Update(self,dt):
        if keys[key.LCTRL] and keys[key.S]:
            DELTS = ["" for n in range(0, len(self.layers[0][0]))]

            for n in range(1, len(self.layers[0])):
                for y in range(0, len(self.layers[0][n])):
                    delta = self.layers[0][n][y]-self.layers[0][n-1][y]
                    DELTS[y] += str(delta)+","
            
            f = open("./Assets/Worlds/worldSAVE.txt","w")
            for D in DELTS:
                f.write(D+"\n")
            f.close()                
                    

    def Render(self,camera):
        self.GenLines()
        self.batches[1].draw()
        self.batches[2].draw()

        self.batches[0].draw()
        

#SHEETS = [pyglet.image.load("./Editor/Spritesheets/"+path) for path in os.listdir("./Editor/Spritesheets")]
SHEETS = [pyglet.image.load("./Assets/Textures/KekkyoKun/kekkyoSheet.png"),
          pyglet.image.load("./Assets/Textures/Environment/simple1.png"),
          ]
for sheet in SHEETS:
    sheet.anchor_x = sheet.width//2
    sheet.anchor_y = sheet.height//2


class Proxy:# like a player, without doing any calculations, purely visual
    def __init__(self, pos=[0,0,0],uname=""):
        self.pos = pos
        self.uname = uname
        #lerping
        self.tgtpos = self.pos
        self.lastUpdateTimer = 1.0
        #graphical
        self.spr = pyglet.sprite.Sprite(img=SHEETS[0],x=0,y=0)
        self.spr.scale = 1.0
        self.spr.scale_x = 0.5
        self.frame = 0
        self.animTimer = 0.0

    def PlayerUpdate(self,newpos,DIR,frame):
        #new position to lerp to
        self.tgtpos = newpos
        self.lastUpdateTimer = 0.0
        #new direction
        self.spr.scale_x = DIR/2.0
        self.frame = frame

    def SetUVs(self):
        self.spr._vertex_list.tex_coords = [    0.0 + 1.0/2.0*(self.frame%2),     0.0, 0.0,
                                            1.0/2.0 + 1.0/2.0*(self.frame%2),     0.0, 0.0,
                                            1.0/2.0 + 1.0/2.0*(self.frame%2),     1.0, 0.0,
                                                0.0 + 1.0/2.0*(self.frame%2),     1.0, 0.0]

    def Update(self, dt):
        self.lastUpdateTimer += dt
        #if self.lastUpdateTimer >= 1.0/20.0:
        #    self.lastUpdateTimer = 1.0/20.0

        self.pos = Lerp3D(self.pos,self.tgtpos,
                          self.lastUpdateTimer*20.0)

    def Render(self, camera=None):
        self.spr.position = camera.GetScreenCoords(self.pos)
        self.spr.scale = camera.scl
        self.SetUVs()
        self.spr.draw()
        
class Player:
    def __init__(self, pos=[0,0,0], uname=""):
        #graphical
        self.spr = pyglet.sprite.Sprite(img=SHEETS[0],x=0,y=0)
        self.spr.scale = 1.0
        self.spr.scale_x = 0.5
        self.frame = 0
        self.animTimer = 0.0
        self.dir = 0
        #arm IK
        self.armOutline = pyglet.shapes.BezierCurve([0,0],[0,0],[0,0],thickness=16,color=(0,0,0))
        self.armInner = pyglet.shapes.BezierCurve([0,0],[0,0],[0,0],thickness=16,color=(255,163,107))
        self.armPos = [0,0]
        self.armOutCircle = pyglet.shapes.Circle(-9999,-9999,radius=32,color=(0,0,0))
        self.armInCircle = pyglet.shapes.Circle(-9999,-9999,radius=24,color=(255,163,107))
        
        #movement
        self.pos = pos
        self.velo = [0,0]
        self.speed = 4.0
        self.layer = 0
        self.grounded = False
        #building
        self.PBUILD = 0
        #network
        self.uname = uname
        self.pulseTimer = 0.0

    def Pulse(self):
        if network and network.state in ["ENTER_CODES","STANDBY"]:
            network.Send(p_type = 0x01, 
                         isStr=True, 
                         DAT="PLAY_UPDATE "+self.uname+" "+str(int(self.pos[0]))+" "+str(int(self.pos[1]))+" "+str(int(self.spr.scale_x*2))+" "+str(self.frame))

    
    def SetUVs(self):
        self.spr._vertex_list.tex_coords = [    0.0 + 1.0/2.0*(self.frame%2),     0.0, 0.0,
                                            1.0/2.0 + 1.0/2.0*(self.frame%2),     0.0, 0.0,
                                            1.0/2.0 + 1.0/2.0*(self.frame%2),     1.0, 0.0,
                                                0.0 + 1.0/2.0*(self.frame%2),     1.0, 0.0]
        
    def Update(self, dt):
        #network update
        self.pulseTimer += dt
        if self.pulseTimer > 1.0/20.0:
            self.pulseTimer = 0.0
            self.Pulse()

        #all temporary
        L = keys[key.LEFT]
        R = keys[key.RIGHT]
        UP = keys[key.UP]

        JUMP = keys[key.Z]
        BUILD = keys[key.X]
        OOK = keys[key.C]
        CROUCH = keys[key.DOWN]




        #if JUMP:
        #    print(self.pos[1], W_HEIGHT)
        if not OOK:
            if JUMP and CROUCH and self.grounded and self.layer != 0:
                self.layer -= 1
                self.pos[1] -= 64.0
                self.velo[1] = -512


            if JUMP and (not CROUCH) and self.grounded:
                self.velo[1] = 1024
                self.layer = 4

            if L or R:
                self.velo[0] = [-1,1][R]*self.speed*128 #blocks per sec
                self.dir = [-1,1][R]
                self.spr.scale_x = [-0.5,0.5][R]
                self.animTimer += dt
                if self.animTimer >= 1.0/6.0:
                    self.frame += 1
                    self.animTimer = 0.0
            
            if BUILD and self.PBUILD == False:
                world.Build(self.pos, [1,-1][keys[key.LCTRL]], 1-1*keys[key.LSHIFT])
            self.PBUILD = BUILD

        SPD = 0.01
        if OOK:
            if L or R:
                self.armPos[0] = Lerp(self.armPos[0], [-self.dir,self.dir][R],1.0-SPD**dt)
            if UP or CROUCH:
                self.armPos[1] = Lerp(self.armPos[1], [-1.0,1.0][UP], 1.0-SPD**dt)
        if not OOK:
            self.armPos[0] = Lerp(self.armPos[0], self.dir*0.5,1.0-SPD*0.5)
            self.armPos[1] = Lerp(self.armPos[1], -0.5,1.0-SPD*0.5)
            
        if not (L or R) or OOK:
            self.animTimer = 1.0
            self.frame = 0
            self.velo[0] = Lerp(self.velo[0],0.0, 1.0-0.01**dt)
        self.velo[1] -= 3096.0*dt

        self.pos[0] += self.velo[0]*dt
        self.pos[1] += self.velo[1]*dt
        GH = world.GetHeight(self.pos,self.layer, not self.grounded)
        W_HEIGHT = GH[0]+64#temp player height
        self.layer = GH[1]

        if self.pos[1] < W_HEIGHT and self.velo[1] <= 0:
            self.pos[1] = W_HEIGHT
            self.velo[1] = 0.0
            self.grounded = True
        else:
            self.grounded = (self.pos[1] - W_HEIGHT) <= 16.0 and self.velo[1] <= 0
            if self.grounded:
                self.layer = GH[1]
        
    def Render(self, camera=None):
        self.spr.position = camera.GetScreenCoords(self.pos)
        self.spr.scale = camera.scl
        self.SetUVs()
        self.spr.draw()
        
        P = list(self.spr.position)
        P[0] += 20*camera.scl*self.dir
        P[1] -= 8*camera.scl
        self.armOutline.points = [[P[0],P[1]+12*camera.scl],
                                  [P[0]+32*camera.scl*self.dir*self.armPos[0],P[1]],
                                  [P[0]+64*camera.scl*self.dir*self.armPos[0],P[1]+32*camera.scl*self.armPos[1]],
                                  ]
        self.armInner.points = self.armOutline.points
        self.armOutline.thickness = 20*camera.scl
        self.armInner.thickness = 8*camera.scl

        self.armInCircle.position = [self.armOutline.points[2][0],self.armOutline.points[2][1]]
        self.armOutCircle.position = self.armInCircle.position
        self.armInCircle.radius = 14*camera.scl
        self.armOutCircle.radius = 20*camera.scl
        self.armOutline.draw()
        self.armOutCircle.draw()
        self.armInner.draw()
        self.armInCircle.draw()
        
        pass

@window.event
def on_mouse_press(x,y,btn,mod):
    global player

@window.event
def on_resize(w,h):
    
    global screenSize,centerX,centerY,camera
    screenSize = [w,h]
    centerX = screenSize[0]//2
    centerY = screenSize[1]//2
    
shouldClose = False
#@window.event
#def on_key_press(symbol,modifiers):
#    global shouldClose
#    if symbol == key.ESCAPE:
#        #change this to pause eventually
#        shouldClose = True
#        #return pyglet.event.EVENT_HANDLED
@window.event
def on_close():
    global shouldClose
    shouldClose = True
    return pyglet.event.EVENT_HANDLED

fps = pyglet.window.FPSDisplay(window,color=(255,255,255,255))
@window.event
def on_draw():
    window.clear()
    game.Render()
    fps.draw()



camera = Camera()

world = World()
game = Game()
game.scene.Add(camera)
game.scene.Add(world)


pressed = False
picked = False

network = None
def update(dt):
    global pressed, picked, network, game
    game.Update(dt)

    if shouldClose:
        if network:
            network.Exit()
        window.close()
        sys.exit()

    while network != None and network.client.connected and audioSys.voice_queue:
        packet = audioSys.voice_queue.popleft()
        network.client.Send(p_type=0x02, isStr=False, DAT=packet)

    if keys[key.M] and pressed == False:
        #audioSys.PlaySample("ook0", -1, pitch=random.randint(90,100)/100, pan=0.0,vol=0.5)
        audioSys.channels[0].volume = [0.0,0.15][audioSys.channels[0].volume == 0.0]
        pressed = True
    elif not keys[key.M] and pressed:
        pressed = False  

    if not picked:
        if keys[key._1]:
            network = NetworkWrapper(True)
            game.scene.Add(network,0)
            picked = True
        elif keys[key._2]:
            network = NetworkWrapper(False)
            game.scene.Add(network,0)
            picked = True
    

FPS_TGT = 1.0/60.0
pyglet.clock.schedule_interval(update,FPS_TGT)

pyglet.app.run(FPS_TGT)
