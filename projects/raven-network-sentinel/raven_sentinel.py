#!/usr/bin/env python3
"""RAVEN NETWORK SENTINEL - local network inventory for Fedora."""
import csv, ipaddress, os, queue, socket, subprocess, threading, tkinter as tk
from tkinter import ttk, messagebox, filedialog

try:
    import psutil
    from scapy.all import ARP, Ether, srp, conf
except ImportError:
    psutil = None
    ARP = Ether = srp = conf = None
try:
    from manuf import manuf
    MAC_PARSER = manuf.MacParser()
except Exception:
    MAC_PARSER = None

PORTS = {21:"FTP",22:"SSH",23:"Telnet",25:"SMTP",53:"DNS",80:"HTTP",
         110:"POP3",139:"NetBIOS",143:"IMAP",443:"HTTPS",445:"SMB",
         554:"RTSP",3306:"MySQL",3389:"RDP",5432:"PostgreSQL",
         5900:"VNC",8080:"HTTP-Alt",8443:"HTTPS-Alt",9100:"Printer",5000:"Web-App"}
BG, PANEL, PANEL2, FG, MUTED, PURPLE = "#10151d", "#182230", "#202d3d", "#e6edf5", "#91a2b7", "#8b5cf6"

def detect_network():
    if psutil is None:
        raise RuntimeError("Install psutil first.")
    route = subprocess.check_output(["ip","-4","route","show","default"], text=True).splitlines()[0].split()
    iface = route[route.index("dev")+1]
    for a in psutil.net_if_addrs().get(iface, []):
        if a.family == socket.AF_INET and a.netmask:
            net = ipaddress.ip_network(f"{a.address}/{a.netmask}", strict=False)
            if ipaddress.ip_address(a.address).is_private:
                return iface, a.address, str(net)
    raise RuntimeError("Could not detect private IPv4 network.")

class App:
    def __init__(self, root):
        self.root=root; root.title("RAVEN NETWORK SENTINEL"); root.geometry("1120x700")
        root.minsize(900,560); root.configure(bg=BG)
        self.events=queue.Queue(); self.stop=threading.Event(); self.devices={}
        self.iface=""; self.localnet=""
        self.style=ttk.Style(); self.style.theme_use("clam")
        self.style.configure("Treeview",background=PANEL,foreground=FG,fieldbackground=PANEL,rowheight=29)
        self.style.configure("Treeview.Heading",background=PANEL2,foreground=FG,relief="flat")
        self.style.map("Treeview",background=[("selected","#49357b")])
        self.build()
        try:
            self.iface, ip, self.localnet=detect_network()
            self.netvar.set(self.localnet); self.ifacelabel.config(text=f"{self.iface}  •  {ip}")
            self.log.set(f"Detected local network: {self.localnet}")
        except Exception as e:
            self.log.set(str(e))
        root.after(120,self.poll)

    def label(self,parent,text,color=FG,size=10,bold=False):
        return tk.Label(parent,text=text,bg=parent["bg"],fg=color,
                        font=("DejaVu Sans",size,"bold" if bold else "normal"))

    def build(self):
        h=tk.Frame(self.root,bg=BG); h.pack(fill="x",padx=22,pady=(18,10))
        self.label(h,"RAVEN",PURPLE,22,True).pack(side="left")
        self.label(h,"  /  NETWORK SENTINEL",FG,15,True).pack(side="left")
        self.status=self.label(h,"● READY","#37d39a",10,True); self.status.pack(side="right")
        bar=tk.Frame(self.root,bg=PANEL,padx=14,pady=12); bar.pack(fill="x",padx=22,pady=6)
        self.label(bar,"LOCAL NETWORK",MUTED,9,True).grid(row=0,column=0,sticky="w")
        self.netvar=tk.StringVar()
        tk.Entry(bar,textvariable=self.netvar,bg=PANEL2,fg=FG,insertbackground=FG,
                 relief="flat",font=("DejaVu Sans",11),width=23).grid(row=1,column=0,pady=(5,0),ipady=7)
        self.label(bar,"INTERFACE",MUTED,9,True).grid(row=0,column=1,sticky="w",padx=12)
        self.ifacelabel=self.label(bar,"detecting",FG,10); self.ifacelabel.grid(row=1,column=1,sticky="w",padx=12,pady=(8,0))
        self.scan=tk.Button(bar,text="▶  DISCOVER DEVICES",command=self.start,bg=PURPLE,fg="white",
                            relief="flat",padx=15,pady=10,font=("DejaVu Sans",10,"bold"))
        self.scan.grid(row=1,column=2,padx=12,pady=(5,0))
        self.stopbtn=tk.Button(bar,text="■ STOP",command=self.stop_scan,bg="#39485b",fg=FG,
                               relief="flat",padx=14,pady=10,state="disabled")
        self.stopbtn.grid(row=1,column=3,pady=(5,0))
        tk.Button(bar,text="↓ EXPORT CSV",command=self.export,bg=PANEL2,fg=FG,relief="flat",
                  padx=14,pady=10).grid(row=1,column=4,padx=12,pady=(5,0))
        cards=tk.Frame(self.root,bg=BG); cards.pack(fill="x",padx=22,pady=8)
        self.devstat=self.card(cards,"DEVICES FOUND","0","#37d39a")
        self.portstat=self.card(cards,"OPEN COMMON PORTS","0","#ffbd69")
        self.unkstat=self.card(cards,"UNKNOWN VENDORS","0",MUTED)
        body=tk.Frame(self.root,bg=PANEL,padx=10,pady=10); body.pack(fill="both",expand=True,padx=22,pady=8)
        self.label(body,"NETWORK INVENTORY",FG,11,True).pack(anchor="w",padx=6,pady=(2,9))
        cols=("ip","mac","vendor","hostname","ports")
        self.tree=ttk.Treeview(body,columns=cols,show="headings")
        for c,t,w in [("ip","IP ADDRESS",125),("mac","MAC ADDRESS",155),("vendor","MANUFACTURER",190),
                      ("hostname","HOSTNAME",190),("ports","OPEN COMMON TCP PORTS",360)]:
            self.tree.heading(c,text=t); self.tree.column(c,width=w,anchor="w")
        sb=ttk.Scrollbar(body,orient="vertical",command=self.tree.yview); self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left",fill="both",expand=True); sb.pack(side="right",fill="y")
        self.tree.bind("<<TreeviewSelect>>",self.details)
        foot=tk.Frame(self.root,bg=BG); foot.pack(fill="x",padx=22,pady=(0,12))
        self.progress=ttk.Progressbar(foot,mode="indeterminate",length=180); self.progress.pack(side="left")
        self.log=tk.StringVar(value="Ready. Only scan networks you own or administer.")
        tk.Label(foot,textvariable=self.log,bg=BG,fg=MUTED,font=("DejaVu Sans",9)).pack(side="left",padx=12)
        self.label(foot,"LOCAL INVENTORY  •  LIMITED TCP CHECK",MUTED,8).pack(side="right")

    def card(self,parent,title,value,color):
        f=tk.Frame(parent,bg=PANEL,padx=16,pady=10); f.pack(side="left",fill="x",expand=True,padx=(0,8))
        self.label(f,title,MUTED,8,True).pack(anchor="w")
        v=self.label(f,value,color,20,True); v.pack(anchor="w",pady=(3,0)); return v

    def validate(self):
        net=ipaddress.ip_network(self.netvar.get().strip(),strict=False)
        if not isinstance(net,ipaddress.IPv4Network) or not net.is_private: raise ValueError("Use a private IPv4 subnet.")
        if net.num_addresses>256: raise ValueError("Safety limit: maximum /24 (256 addresses).")
        local=ipaddress.ip_network(self.localnet,strict=False)
        if not (net.subnet_of(local) or local.subnet_of(net)): raise ValueError("Range must match the detected local network.")
        return net

    def start(self):
        if ARP is None:
            messagebox.showerror("Missing packages","Install: python3 -m pip install scapy psutil manuf"); return
        if os.geteuid()!=0:
            messagebox.showwarning("Permissions","ARP discovery needs raw-socket permissions.\nRun: sudo -E python3 raven_network_sentinel.py"); return
        try: net=self.validate()
        except Exception as e: messagebox.showerror("Network range",str(e)); return
        self.stop.clear(); self.scan.config(state="disabled"); self.stopbtn.config(state="normal")
        self.status.config(text="● SCANNING",fg="#ffbd69"); self.progress.start(12)
        self.log.set(f"Discovering devices in {net} ...")
        threading.Thread(target=self.worker,args=(net,),daemon=True).start()

    def stop_scan(self):
        self.stop.set(); self.log.set("Stopping...")

    def worker(self,net):
        try:
            conf.verb=0
            ans,_=srp(Ether(dst="ff:ff:ff:ff:ff:ff")/ARP(pdst=str(net)),timeout=3,retry=1,verbose=False)
            for _,r in ans:
                if self.stop.is_set(): break
                ip,mac=r.psrc,r.hwsrc.lower()
                try: host=socket.gethostbyaddr(ip)[0]
                except Exception: host="—"
                try: vendor=MAC_PARSER.get_manuf(mac) if MAC_PARSER else None
                except Exception: vendor=None
                opened=[]
                for p,name in PORTS.items():
                    if self.stop.is_set(): break
                    try:
                        with socket.socket() as s:
                            s.settimeout(.22)
                            if s.connect_ex((ip,p))==0: opened.append(f"{p}/{name}")
                    except OSError: pass
                d={"ip":ip,"mac":mac,"vendor":vendor or "Unknown","hostname":host,"ports":opened}
                self.events.put(("device",d))
            self.events.put(("done",None))
        except Exception as e: self.events.put(("error",str(e)))

    def poll(self):
        try:
            while True:
                kind,d=self.events.get_nowait()
                if kind=="device":
                    self.devices[d["ip"]]=d
                    vals=(d["ip"],d["mac"],d["vendor"],d["hostname"],", ".join(d["ports"]) or "None detected")
                    if self.tree.exists(d["ip"]): self.tree.item(d["ip"],values=vals)
                    else: self.tree.insert("","end",iid=d["ip"],values=vals)
                    self.update_stats()
                elif kind=="done":
                    self.progress.stop(); self.scan.config(state="normal"); self.stopbtn.config(state="disabled")
                    self.status.config(text="● COMPLETE",fg="#37d39a")
                    self.log.set(f"Finished: {len(self.devices)} device(s) discovered.")
                elif kind=="error":
                    self.progress.stop(); self.scan.config(state="normal"); self.stopbtn.config(state="disabled")
                    self.status.config(text="● ERROR",fg="#ff6b75"); self.log.set(d); messagebox.showerror("Scan error",d)
        except queue.Empty: pass
        self.root.after(120,self.poll)

    def update_stats(self):
        self.devstat.config(text=str(len(self.devices)))
        self.portstat.config(text=str(sum(len(x["ports"]) for x in self.devices.values())))
        self.unkstat.config(text=str(sum(x["vendor"]=="Unknown" for x in self.devices.values())))

    def details(self,_=None):
        sel=self.tree.selection()
        if not sel:return
        d=self.devices.get(sel[0])
        if d:
            messagebox.showinfo("Device details",f"IP: {d['ip']}\nMAC: {d['mac']}\nVendor: {d['vendor']}\nHostname: {d['hostname']}\n\nOpen common TCP ports:\n"+("\n".join(d["ports"]) or "None detected")+"\n\nAn open port is not proof of a vulnerability.")

    def export(self):
        if not self.devices: messagebox.showinfo("Export","No scan results yet."); return
        p=filedialog.asksaveasfilename(defaultextension=".csv",filetypes=[("CSV","*.csv")],initialfile="raven_inventory.csv")
        if not p:return
        with open(p,"w",newline="",encoding="utf-8-sig") as f:
            w=csv.writer(f); w.writerow(["IP","MAC","Vendor","Hostname","Open common TCP ports"])
            for d in self.devices.values(): w.writerow([d["ip"],d["mac"],d["vendor"],d["hostname"],"; ".join(d["ports"])])
        messagebox.showinfo("Export complete",f"Saved to:\n{p}")

if __name__=="__main__":
    root=tk.Tk(); App(root); root.mainloop()