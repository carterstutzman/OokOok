import sounddevice as sd
import wave
import os,math
import numpy as np
from collections import deque

def KEY(STEP): #Key Number
   return ((2**(1/12))**(STEP-49))#*440


def load(file):
    temp = wave.Wave_read(file)
    temp2 = temp.readframes(temp.getnframes())
    new = []
    for n in range(0, int(len(temp2)),2):

        #try:
            int_sample = int.from_bytes([temp2[n],temp2[n+1]], "little", signed=True)
            new.append(int_sample/32768)
        #except:
        #    pass

    return new, temp.getframerate(), temp.getnframes(), temp
def save(path,data,framerate=44100):
    import struct
    with wave.open(path,"w") as f:
          
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(framerate)
        for samples in data:
            #for sample in samples:
            samples = int(samples * (2**15-1))
            f.writeframes(struct.pack("<h",samples))

def hermite(x0, x1, x2, x3, t):


	
	diff = x1 - x2
	c1 = x2 - x0
	c3 = x3 - x0 + 3 * diff

	c2 = -(2 * diff + c1 + c3)

	out = 0.5 * ((c3 * t + c2) * t + c1) * t + x1
	return out

class Sample:
    def __init__(self, path, loop=True):
        if path not in ["SINE", "SAW", "SQUARE", "TRIANGLE"]:
            self.type = "SAMPLE"
            self.data = load(path)[0]
            self.nsamples = len(self.data)
            
        else:
            self.type = self.path

        self.loop = loop

    def GetData(self,i):
        
        f = i - int(i)
        
        #print(i)
        i = int(i)
        if self.type == "SAMPLE":
                
            return (self.data[i % self.nsamples])*(1.0-f) + (self.data[(i+1) % self.nsamples])*(f)
            
            
            #if (i < 0):
            #    return self.data[self.nsamples - (i%self.nsamples)]
        if self.type == "SINE":
            return math.sin(i)
        
        

class Channel:
    def __init__(self, ):

        self.playing = False

        self.data = [0 for n in range(0, 44100)]


        #changeable
        self.volume = 1.0
        self.pan = 0.0
        self.pitch = 1.0

        #internal
        self.sample = None
        self.pos = 0


    def Play(self, sample, pitch=1.0, vol=1.0, pan=0.0):
        self.sample = sample
        self.playing = True
        self.pos = 0
        self.volume = vol
        self.pitch = pitch
        self.pan  = pan

    def Stop(self):
        self.data = [0 for n in range(0,44100)]
        self.sample = None
        self.playing = False
        self.pos = 0
    def Update(self, frames, masterPitch=1.0):
        #######print(frames, self.samples, self.playing)
        #temp = GetData((i + pos) * pitch) / 32767.0
        if self.sample != None and self.playing:
            for x in range(0, frames):
                S = self.sample.GetData((self.pos + x)*self.pitch*masterPitch)
                self.data[x] = S * self.volume
                ######print(S)
            self.pos += x
            if self.pos > self.sample.nsamples*1.0/self.pitch and self.sample.loop == False:
                self.Stop()

    def GetData(self,frames=44100):
        return self.data[0:frames]



#for the voice chat
class StreamingChannel:
    def __init__(self):
        self.data = []
        self.pos = 0

        self.packets = {}


        
    def AddChunk(self,chunk):        
        self.data += chunk
        if len(self.data) > 4800:
            del self.data[:-1600]

    def GetData(self, frames):        
        step = 16000 / 44100
        if len(self.data) < int(frames * step) + 1:
            return [0] * frames
        out = [self.data[int(i * step)] for i in range(frames)]
        del self.data[:int(frames * step)]
        return out

    
    def GetAmplitude(self):
        if self.data == []:
            return 0.0
        return max(max(self.data),abs(min(self.data)))
    

# Parameters
samplerate = 44100                    
class Drippy:
    def __init__(self,samplerate=44100,channels=16, voiceChats=0):
        self.samplerate = samplerate
        self.numChannels = channels
        self.numVoiceChats = voiceChats
        self.channels = []
        self.voiceChats = []

        self.stream = None
        self.samples = []
        
        self.masterPitch = 1.0
        self.voiceChat = True
        self.voiceBytes = bytearray()

        self.voice_queue = deque(maxlen=50)
        
        self.voiceGain = 1.0
        self.noiseFloor = 0.0

        self.ReInit()

    def ReInit(self):
        self.samples = []
        self.channels = [Channel() for n in range(0, self.numChannels)]
        self.voiceChats = [StreamingChannel() for n in range(0, self.numVoiceChats)]
        if self.stream != None:
            self.stream.close()

        self.stream = sd.OutputStream(samplerate=samplerate, channels=2, callback=self.OutputCallback, latency="low")
        self.stream.start()
        self.input = sd.InputStream(samplerate=16000,channels=1,callback=self.InputCallback, latency="low")
        self.input.start()
    def PlaySample(self,alias,chan=-1, pitch=1.0, vol=1.0,pan=0.0):
        if chan == -1:
            for x in range(0, len(self.channels)):
                if not self.channels[x].playing:
                    self.channels[x].Play(self.samples[self.samples.index(alias)+1],pitch,vol,pan)
                    break
        else:
            if not self.channels[chan].playing:
                self.channels[chan].Play(self.samples[self.samples.index(alias)+1], pitch, vol, pan)
    
    def LoadSample(self,path,alias,loop=True):
        self.samples.append(alias)
        S = Sample(path, loop)
        self.samples.append(S)
    
    def SetVolume(self, chan, newVol):
        self.channels[chan].volume = newVol
    def SetPitch(self, chan, newPitch):
        self.channels[chan].pitch = newPitch
    
    def OutputCallback(self,outdata,frames,time2,status):   
        L = []
        R = []
        dat = []
        for c in self.channels:
            c.Update(frames,self.masterPitch)
            dat.append(c.GetData(frames))

        for v in self.voiceChats:
            dat.append(v.GetData(frames))
        
        MAX = 0
        for y in range(0, frames):
            A = 0
            B = 0
            tot = 1.0
            for x in range(0, len(dat)):
                
                if x < self.numChannels:
                    pan = self.channels[x].pan
                else:
                    pan = 0.0
                    
                panR = 0.5*(pan+1.0)
                panL = 1.0-panR
                A += dat[x][y] * panL
                B += dat[x][y] * panR
            
            #tan limit
            if A < -3.0:
                A = -1.0
            elif A > 3.0:
                A = 1.0
            else:
                a2 = A * A
                A = A * (27.0 + a2) / (27.0 + 9.0 * a2)

            if B < -3.0:
                B = -1.0
            elif B > 3.0:
                B = 1.0
            else:
                b2 = B * B
                B = B * (27.0 + b2) / (27.0 + 9.0 * b2)
            L += [A]
            R += [B]
            


        outdata[:] = [[L[n], R[n]] for n in range(0,frames)]
        
            
    def InputCallback(self, indata, frames, time2, status):
        if self.voiceChat:
            mono1d = indata[:, 0] * self.voiceGain

            pcm = np.clip(mono1d * 32767, -32768, 32767).astype("<i2").tobytes()
            self.voiceBytes.extend(pcm)
            
            CHUNK_BYTES = 512
            while len(self.voiceBytes) >= CHUNK_BYTES:
                self.voice_queue.append(bytes(self.voiceBytes[:CHUNK_BYTES]))
                del self.voiceBytes[:CHUNK_BYTES]


    def HandleMessage(self, msg):
        ######print("Audio System :", msg)
        data = msg.split(" ")
        outMsg = ""
        if data[0] == "LOADPIANO":
            i = 0
            for a in os.listdir("./samples/piano"):
                try:
                    self.LoadSample("./samples/piano/"+a, str(i), loop = False)
                    
                except:
                    pass
                i+=1
            outMsg = "LOADED PIANO SAMPLES"
        if data[0] == "LOADSYNTH":
            i = 0
            for a in os.listdir("./samples/synth"):
                self.LoadSample("./samples/synth/"+a, "S"+str(i), loop=True)
                i += 1
        if data[0] == "PLAY":
            self.PlaySample(data[1], -1, float(data[2]), float(data[3]), float(data[4]))
        if data[0] == "PLAYKEY":
            self.PlaySample(data[1], -1, KEY(int(data[2])), float(data[3]), float(data[4]))
        if data[0] == "PLAYEXPLICIT":
            self.PlaySample(data[1], int(data[2]), float(data[3]), float(data[4]), float(data[5]))
        if data[0] == "SETVOL":
            self.SetVolume(int(data[1]), float(data[2]))
        if data[0] == "SETPITCH":
            self.SetPitch(int(data[1]), float(data[2]))
        
        if data[0] == "CHORD":
            self.PlaySample(str(int(data[1])+0), -1)
            self.PlaySample(str(int(data[1])+4), -1)
            self.PlaySample(str(int(data[1])+7), -1)
            self.PlaySample(str(int(data[1])+11), -1)
            


        if data[0] == "STOP":
            self.channels[int(data[1])].Stop()

        if data[0] == "LOAD":
            self.LoadSample(data[1], data[2], int(data[3]))
            ######print(self.samples)
        return outMsg
        
#################
