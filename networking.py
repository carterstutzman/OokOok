import socket
import os
import struct
import time


M1 = "0123456789. "
M2 = "NICKSPAGTED-"
def Encode(STR):
    OUT = list(" "*len(STR))
    for n in range(0, len(STR)):
        OUT[n] = M2[M1.index(STR[n])]
    return "".join(OUT)
def Decode(STR):
    OUT = list(" "*len(STR))
    for n in range(0, len(STR)):
        OUT[n] = M1[M2.index(STR[n])]
    return "".join(OUT)

STUNS = [
  "stun.l.google.com",   #address  74.125.192.127
  "stun1.l.google.com",  #address 172.217.192.127
  "stun2.l.google.com",  #address 142.250.15.127
  "stun3.l.google.com",  #address 108.177.15.127
  "stun4.l.google.com",  #address 108.177.119.127
]
STUN_SERV = ("stun.l.google.com", 19302) 
MAGIC_COOKIE = 0x2112A442

def GetSTUNData(sock):
    
    trans_id = os.urandom(12)
    header = struct.pack("!HHI12s", 0x0001, 0, MAGIC_COOKIE, trans_id)
    sock.sendto(header, STUN_SERV)
    
    data,other = sock.recvfrom(2048)
    msg_type, msg_len, cookie, resp_id = struct.unpack("!HHI12s",data[:20])
    if (msg_type != 0x0101 or cookie != MAGIC_COOKIE or resp_id != trans_id):
        raise RuntimeError("Invalid STUN Response")

    #parsing return data
    offset = 20
    while offset < 20+msg_len:
        attr_type, attr_len = struct.unpack("!HH",data[offset:offset+4])
        attr_val = data[offset+4:offset+4+attr_len]
        if attr_type == 0x0020:
            NONE, family, x_port, x_ip = struct.unpack("!BBHI",attr_val[:8])
            if family == 0x01:
                port = x_port ^ (MAGIC_COOKIE >> 16)
                ip_int = x_ip ^ MAGIC_COOKIE
                ip = socket.inet_ntoa(struct.pack("!I",ip_int))
                extIP = ip
                extPORT = port

                CODE = Encode(str(extIP)+" "+str(extPORT))
                print("CODE :",CODE)
                print("RAW  :",Decode(CODE))
                return extIP, extPORT, CODE

        offset += 4 + ((attr_len+3) & ~3)        

class Server:
    def __init__(self,uname="(Server)",packet_parser=None):
        self.uname = uname
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.settimeout(15.0)
        
        self.socket.bind(("0.0.0.0",0))
        
        self.extIP = ""
        self.extPORT = 0

        self.peers = []

        self.unames = {}

        self.u_indexes = {}
        self.uids = [0,1,2,3,4,5,6,7] #assume 8 maximum client for now

        self.CODE = ""

        self.last_sent_time = time.monotonic()
        self.last_burst_time = time.monotonic()
        self.last_important_time = time.monotonic()

        self.extIP,self.extPORT,self.CODE = GetSTUNData(self.socket)
        self.socket.setblocking(False)
        self.packet_parser = packet_parser

        self.conIndex = 0

        self.pendingIndex = 0
        #pend_id -> [uname, packet_data]
        self.pending_packets = {}

    def CodeToAddr(self,CODE):
        temp = Decode(CODE).split(" ")
        return (temp[0],int(temp[1]))
    
    def RegisterIndex(self,uname):
        self.u_indexes[uname] = self.uids[0]
        del self.uids[0]
        if ("Connecting..." not in uname):
            print(uname, "connected!")
            self.SendUsernameData()#important

    def AddUser(self, uname, addr):
        if isinstance(addr,str):
            addr = self.CodeToAddr(addr)
        if uname not in self.unames.keys() and addr not in self.unames.values():
            self.unames[uname] = addr
            self.peers.append(addr)
            self.RegisterIndex(uname)  
        else:
            pass
            #print("Username already present")
            #todo, reconnect, discard the old one
    
    def RemoveUser(self,uname):
        addr = self.unames.pop(uname,None)
        if addr in self.peers:
            self.peers.remove(addr)
        if uname in self.u_indexes:
            self.uids = [self.u_indexes.pop(uname)]+self.uids

        self.pending_packets = {
            k: v for k, v in self.pending_packets.items() if k[0] != uname
        }
        
        self.SendUsernameData()

    def ReplaceUsername(self,old,new):
        addr = self.unames.pop(old,None)
        if addr != None:
            self.unames[new] = addr

            self.uids = [self.u_indexes[old]] + self.uids
            self.u_indexes.pop(old,None)
            #move pending packets to new username
            new_pending = {}
            for (u, pkt_id), pkt in self.pending_packets.items():
                new_pending[(new if u == old else u, pkt_id)] = pkt
            self.pending_packets = new_pending
            self.RegisterIndex(new)

    def AddNewUser(self,addr):
        self.AddUser("Connecting..."+" "*self.conIndex,addr)
        self.conIndex = (self.conIndex+1) % 8

    def RefreshClock(self):
        self.last_sent_time = time.monotonic()

    def KeepAlive(self,):
        if self.peers == []:
            #print("Keep Alive Sent : ",STUN_SERV)
            header = struct.pack("!HHI12s", 0x0001, 0, MAGIC_COOKIE, os.urandom(12))
            self.socket.sendto(header,STUN_SERV)
            self.RefreshClock()
        else:
            for peer in self.peers:
                #print("Keep Alive Sent : ", peer)
                self.socket.sendto(b"\x00", peer)
                self.RefreshClock()

    def SendUsernameData(self):
        entries = []
        for uname in self.unames:
            idx = self.u_indexes.get(uname)
            if idx is not None and not uname.startswith("Connecting..."):
                entries.append(f"{uname} {idx}")
        data = "USERNAME_TABLE " + " ".join(entries)
        self.SendToAllImportant(p_type=0x04, isStr=True, DAT=data)

    def Poll(self):
        while True:
            try:
                data, addr = self.socket.recvfrom(2048)
                
                if addr not in self.peers:
                    #print("Server: Unknown peer connected")
                    continue
                sender = None
                for uname,addr2 in self.unames.items():
                    if addr2 == addr:
                        sender = uname
                        break

                if data[0] == 0x05 and sender != None:#important header from client (need to respond)
                    print("Server responding to important info from",sender)
                    self.Send(sender,p_type=0x06,isStr=False, DAT=bytes([data[1]]))
                    data = data[2:]

                if data[0] == 0x00:
                    #print("Server: Kept alive by client")
                    continue
                #elif data[0] == 0x01:
                #    #game code, send as is? or pass thru
                #    pass
                elif data[0] == 0x03:
                    #handshake successful
                    uname = str(data[1:],"utf-8")
                    for uname2,addr2 in self.unames.items():
                        if addr2 == addr:
                            self.ReplaceUsername(uname2,uname)
                            self.Send(uname,p_type=0x00)
                            break
                    
                    
                    continue

                elif data[0] == 0x06:
                    #acknowledge important packet receipt
                    packet_id = int(data[1])
                    self.pending_packets.pop((sender,packet_id), None)
                    continue
                elif data[0] == 0xff: #todo, actual player leaving confirmation
                    print("PLAYER LEFT")
                    #player left
                    self.RemoveUser(str(data[1:],"utf-8"))
                    continue
                #callback call
                self.packet_parser(addr, data)
                self.SendToAllPassThru(sender=addr,DAT=data)
                #echo
                #self.SendAll(str(data,"utf-8"))
            except BlockingIOError:
                #no more packets
                break
            except ConnectionResetError:
                #windows specific
                continue
            except TimeoutError:
                continue

    def SendImportant(self, uname="", p_type=0x01, isStr=False, DAT='\x00'):
        if isStr:
            data = DAT.encode("utf-8")
        else:
            data = DAT
        
        packet = bytes([0x05, self.pendingIndex, p_type]) + data
        self.pending_packets[(uname,self.pendingIndex)] = packet
        self.pendingIndex = (self.pendingIndex+1)%256
    
    def SendToAllImportant(self, p_type=0x01,isStr=False, DAT=b'\x00'):
        for uname,addr in self.unames.items():
            self.SendImportant(uname,p_type,isStr,DAT)
        

    def Send(self, uname="", p_type=0x01, isStr=False, DAT=b'\x00'):
        if isStr:
            data = DAT.encode("utf-8")
        else:
            data = DAT

        packet = bytes([p_type]) + data
        self.socket.sendto(packet, self.unames[uname])
        self.RefreshClock()

    def SendPassThru(self,uname,DAT,index=0x00):

        to_insert = bytes([index])
        i = 1
        DAT = DAT[:i] + to_insert + DAT[i:]

        self.socket.sendto(DAT, self.unames[uname])
    def SendToAll(self,p_type=0x01,isStr=False, DAT=b'\x00'):
        for uname,addr in self.unames.items():
            self.Send(uname=uname,p_type=p_type,isStr=isStr,DAT=DAT)

    def SendToAllPassThru(self,sender="",DAT=b'\x00'):
        sender_index = 0
        for uname,addr in self.unames.items():
            if addr == sender:
                sender_index = self.u_indexes[uname]
                if (sender_index == None):
                    sender_index = 0
                
                #print(uname,addr,sender_index)#always printing 0 for some reason, sender index is not working

                break
        for uname,addr in self.unames.items():
            if addr != sender:
                self.SendPassThru(uname, DAT, sender_index)



    def Update(self,dt):
        self.Poll()
        if time.monotonic() - self.last_burst_time > 0.5 and self.conIndex > 0:
            for uname,addr in self.unames.items():
                if uname.startswith("Connecting..."):
                    self.Send(uname,0x03)
                    print("Server is sending handshake")

            self.last_burst_time = time.monotonic()
        if time.monotonic() - self.last_sent_time > 15.0:
            self.KeepAlive()

        if self.pending_packets != {} and time.monotonic() - self.last_important_time > 0.1:
            for (uname, pkt_id), packet in self.pending_packets.items():
                if uname in self.unames:
                    self.socket.sendto(packet, self.unames[uname])
            self.last_important_time = time.monotonic()
        
        
    def Render(self,camera=None):
        pass


class Client:
    def __init__(self, uname="(Client)", packet_parser=None):
        self.uname = uname
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.settimeout(15.0)
        self.socket.bind(("0.0.0.0",0))
        
        self.extIP = ""
        self.extPORT = 0

        self.serv = ("","")
        self.CODE = ""

        self.last_sent_time = time.monotonic()
        self.last_burst_time = time.monotonic()
        self.last_important_time = time.monotonic()

        self.pendingIndex = 0
        #pend_id -> [uname, packet_data]
        self.pending_packets = {}
        self.seen_ids = []

        self.extIP,self.extPORT,self.CODE = GetSTUNData(self.socket)
        self.socket.setblocking(False)

        self.packet_parser = packet_parser

        self.connecting = False
        self.connected = False
        
    def RefreshClock(self):
        self.last_sent_time = time.monotonic()
        pass
    def KeepAlive(self,):
        if self.serv == ("", ""):
            #print("Keep Alive Sent : ",STUN_SERV)
            header = struct.pack("!HHI12s", 0x0001, 0, MAGIC_COOKIE, os.urandom(12))
            self.socket.sendto(header,STUN_SERV)
            self.RefreshClock()
        else:
            #print("Keep Alive Sent : ", self.serv)
            self.socket.sendto(b"\x00", self.serv)
            self.RefreshClock()

    def CodeToAddr(self, CODE):
        temp = Decode(CODE).split(" ")
        return (temp[0], int(temp[1]))

    def ConnectToServer(self, CODE):
        self.serv = self.CodeToAddr(CODE)
        self.connecting = True
        
    def Poll(self):
        while True:
            try:
                data, addr = self.socket.recvfrom(2048)
                if addr != self.serv:
                    continue
                elif data[0] == 0x00:
                    #print("Client : Kept alive by server")
                    if self.connected == True and self.connecting == True:
                        self.connecting = False
                        print("Fully connected (after pulse sent)")
                        
                    continue
                elif data[0] == 0x03:
                    #we shook hands, now just need to stop
                    #self.connecting = False
                    if self.connected == True:
                        self.connecting = False

                    self.connected = True
                    continue

                elif data[0] == 0x05:#important message received
                    id = data[1]
                    self.Send(p_type=0x06, isStr=False, DAT=bytes([id]))
                    if id in self.seen_ids:
                        continue
                    self.seen_ids.append(id)
                    if len(self.seen_ids) > 32:
                        self.seen_ids.pop(0)
                    data = data[2:]

                elif data[0] == 0x06:
                    packet_id = data[1]
                    self.pending_packets.pop(packet_id,None)
                    continue
                #callback call
                self.packet_parser(addr, data)
            except BlockingIOError:
                #no more packets
                break
            except ConnectionResetError:
                #windows specific
                continue
            except TimeoutError:
                continue

    def Send(self, p_type=0x01, isStr=False, DAT=b"\0x00"):
        if isStr:
            data = DAT.encode("utf-8")
        else:
            data = DAT

        packet = bytes([p_type]) + data
        #if isStr:
        #    print(str(packet,"utf-8"))
        self.socket.sendto(packet, self.serv)
        self.RefreshClock()
    def SendImportant(self,p_type=0x01, isStr=False, DAT=b'\x00'):
        if isStr:
            data = DAT.encode("utf-8")
        else:
            data = DAT
        
        packet = bytes([0x05, self.pendingIndex, p_type]) + data
        self.pending_packets[self.pendingIndex] = packet
        self.pendingIndex = (self.pendingIndex+1) % 256

    def Update(self,dt):
        self.Poll()
        if self.connecting and time.monotonic()-self.last_burst_time > 0.5:
            self.Send(0x03,isStr=True,DAT=self.uname)
            self.last_burst_time = time.monotonic()
            print("Client is sending handshake", time.time())

        
        if time.monotonic() - self.last_sent_time > 15.0:
            self.KeepAlive()

        if self.pending_packets != {} and time.monotonic()-self.last_important_time > 0.1:
            for id,packet in self.pending_packets.items():
                self.socket.sendto(packet,self.serv)
            self.last_important_time = time.monotonic()
            print("Client firing important bursts!")
            
    
        
    def Render(self,camera=None):
        pass
