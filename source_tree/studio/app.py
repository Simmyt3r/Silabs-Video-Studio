"""Offline desktop studio: editable storyboard, local assets, isolated worker jobs."""
import json, os, sys, threading, subprocess, uuid, queue, wave
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog, colorchooser
from timeline import scene, load, save, import_media, validate_scene, MOTIONS, from_paragraphs
from characters import character, validate_character, avatar_frame
ROOT=Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parents[1]
DATA=Path(os.environ.get('LOCALAPPDATA',Path.home()))/'SilabsVideoStudio'/'projects';DATA.mkdir(parents=True,exist_ok=True)
class Studio:
    def __init__(self,win):
        self.win=win;win.title('Silabs Video Studio | Offline');win.geometry('1150x750');win.minsize(900,650);self.project=None;self.rows=[];self.characters=[];self.selected=None;self.proc=None;self.busy=False;self.events=queue.Queue();self.cancelled=False
        win.protocol('WM_DELETE_WINDOW',self.close);win.after(100,self.poll)
        top=ttk.Frame(win,padding=12);top.pack(fill='x');ttk.Label(top,text='SILABS  /  VIDEO STUDIO',font=('Segoe UI',20,'bold')).pack(anchor='w');ttk.Label(top,text='Local projects • Offline rendering • No API keys').pack(anchor='w')
        bar=ttk.Frame(top);bar.pack(fill='x',pady=8);self.name=tk.StringVar(value='Untitled project');ttk.Entry(bar,textvariable=self.name).pack(side='left',fill='x',expand=True);self.controls=[]
        for txt,fn in [('New project',self.new),('Open',self.open),('Save',self.save),('Folder',self.folder),('Characters',self.character_manager),('Hardware / models',self.info)]:self.button(bar,txt,fn)
        main=ttk.Panedwindow(win,orient='horizontal');main.pack(fill='both',expand=True,padx=12,pady=4);left=ttk.Frame(main,padding=8);right=ttk.Frame(main,padding=8);main.add(left,weight=1);main.add(right,weight=2)
        ttk.Label(left,text='Story idea',font=('Segoe UI',12,'bold')).pack(anchor='w');self.idea=tk.Text(left,height=6,wrap='word');self.idea.pack(fill='x');self.button(left,'AI → create storyboard',lambda:self.job('storyboard'),side='top');self.button(left,'Draft scenes (no AI)',self.draft_storyboard,side='top');self.button(left,'Narrate all unvoiced scenes',lambda:self.job('voice_all'),side='top')
        ttk.Label(left,text='Scene timeline',font=('Segoe UI',12,'bold')).pack(anchor='w',pady=(12,4));self.list=tk.Listbox(left,exportselection=False);self.list.pack(fill='both',expand=True);self.list.bind('<<ListboxSelect>>',self.choose)
        b=ttk.Frame(left);b.pack(fill='x');
        for txt,fn in [('Add',self.add),('Delete',self.delete),('↑',lambda:self.move(-1)),('↓',lambda:self.move(1))]:self.button(b,txt,fn)
        ttk.Label(right,text='Scene editor',font=('Segoe UI',14,'bold')).pack(anchor='w');self.title=tk.StringVar();self.duration=tk.StringVar(value='5');self.motion=tk.StringVar(value='zoom-in');self.asset=tk.StringVar(value='No image / audio / video');self.character_name=tk.StringVar(value='None');
        for label,var in [('Title',self.title),('Duration (seconds)',self.duration)]:ttk.Label(right,text=label).pack(anchor='w',pady=(6,0));ttk.Entry(right,textvariable=var).pack(fill='x')
        ttk.Label(right,text='Camera movement').pack(anchor='w',pady=(6,0));ttk.Combobox(right,textvariable=self.motion,values=MOTIONS,state='readonly').pack(fill='x')
        ttk.Label(right,text='Character (original vector actor with audio-driven mouth)').pack(anchor='w',pady=(6,0));self.character_combo=ttk.Combobox(right,textvariable=self.character_name,values=['None'],state='readonly');self.character_combo.pack(fill='x');ttk.Label(right,text='Visual description / AI image prompt').pack(anchor='w',pady=(8,0));self.visual=tk.Text(right,height=5,wrap='word');self.visual.pack(fill='x');ttk.Label(right,text='Dialogue / narration / captions').pack(anchor='w',pady=(8,0));self.dialogue=tk.Text(right,height=5,wrap='word');self.dialogue.pack(fill='x');ttk.Label(right,textvariable=self.asset,wraplength=640).pack(anchor='w',pady=6)
        for items in [[('Import image',lambda:self.media('image')),('Generate image',lambda:self.job('image')),('Import audio',lambda:self.media('audio')),('Generate voice',lambda:self.job('voice'))],[('Import video',lambda:self.media('video')),('Open scene media',self.preview),('Generate AI video clip',lambda:self.job('video')),('Save scene',self.save_scene)]]:
            b=ttk.Frame(right);b.pack(fill='x',pady=3)
            for txt,fn in items:self.button(b,txt,fn)
        footer=ttk.Frame(win,padding=12);footer.pack(fill='x');self.res=tk.StringVar(value='1280x720');ttk.Combobox(footer,textvariable=self.res,values=('1280x720','1920x1080','720x1280','640x360'),width=14,state='readonly').pack(side='left');self.button(footer,'Export film (MP4)',lambda:self.job('timeline'));self.cancel=ttk.Button(footer,text='Cancel job',command=self.stop,state='disabled');self.cancel.pack(side='left',padx=4);self.status=tk.StringVar(value='Create or open a project. Rendering works with imported media or placeholders.');ttk.Label(footer,textvariable=self.status,wraplength=630).pack(side='left',padx=8)
    def button(self,parent,text,fn,side='left'):
        b=ttk.Button(parent,text=text,command=lambda:self.guard(fn));b.pack(side=side,padx=2,pady=2);self.controls.append(b);return b
    def guard(self,fn):
        if self.busy:return
        try:fn()
        except Exception as e:messagebox.showerror('Silabs Studio',str(e))
    def txt(self,w):return w.get('1.0','end-1c')
    def settext(self,w,value):w.delete('1.0','end');w.insert('1.0',value)
    def ensure(self):
        if self.project is None:self.new(preserve_idea=True)
    def new(self,preserve_idea=False):
        if self.project:self.save()
        self.project=DATA/uuid.uuid4().hex;self.project.mkdir();self.rows=[];self.characters=[];self.name.set('Untitled project');
        if not preserve_idea:self.settext(self.idea,'')
        self.selected=None;self.update_character_choices();self.refresh();self.save();self.status.set('New project created.')
    def open(self):
        if self.project:self.save()
        f=filedialog.askopenfilename(initialdir=DATA,filetypes=[('Silabs project','project.json')]);
        if not f:return
        p=Path(f);d=load(p);self.project=p.parent;self.name.set(d['name']);self.settext(self.idea,d['text']);self.rows=d['scenes'];self.characters=d['characters'];self.selected=None;self.update_character_choices();self.refresh(0 if self.rows else None);self.status.set('Project opened.')
    def save(self):
        if not self.project:return
        self.commit();save(self.project/'project.json',dict(name=self.name.get(),text=self.txt(self.idea),scenes=self.rows,characters=self.characters))
    def save_scene(self):self.save();self.refresh(self.selected)
    def folder(self):
        self.ensure();self.showfile(self.project)
    def showfile(self,p):
        if hasattr(os,'startfile'):os.startfile(p)
        else:subprocess.Popen(['xdg-open',str(p)])
    def refresh(self,index=None):
        self.list.delete(0,'end');
        for i,s in enumerate(self.rows):self.list.insert('end',f'{i+1:02}  {s["title"]}  ·  {s["duration"]:g}s')
        self.selected=index
        if index is not None:self.list.selection_set(index);self.list.see(index);self.populate(self.rows[index])
        else:self.populate(scene(''))
    def populate(self,s):
        self.title.set(s['title']);self.duration.set(str(s['duration']));self.motion.set(s['motion']);self.settext(self.visual,s['visual']);self.settext(self.dialogue,s['dialogue']);self.asset.set(f"Image: {s['image'] or 'placeholder'} | Audio: {s['audio'] or 'silent'} | Video: {s['video'] or 'none'}");self.character_name.set(next((c['name'] for c in self.characters if c['id']==s['character_id']),'None'))
    def commit(self):
        if self.selected is None:return
        self.rows[self.selected]=validate_scene(self.rows[self.selected]|dict(title=self.title.get(),duration=self.duration.get(),motion=self.motion.get(),visual=self.txt(self.visual),dialogue=self.txt(self.dialogue),character_id=next((c['id'] for c in self.characters if c['name']==self.character_name.get()),'')))
    def choose(self,e=None):
        if self.busy:return
        sel=self.list.curselection();
        if not sel or sel[0]==self.selected:return
        try:self.commit();self.refresh(sel[0])
        except Exception as ex:messagebox.showerror('Scene',str(ex));self.list.selection_clear(0,'end');self.list.selection_set(self.selected)
    def add(self):self.ensure();self.commit();self.rows.append(scene(f'Scene {len(self.rows)+1}'));self.refresh(len(self.rows)-1);self.save()
    def delete(self):
        if self.selected is None:return
        if not messagebox.askyesno('Delete scene','Remove selected scene? Media files are kept.'):return
        i=self.selected;self.rows.pop(i);self.refresh(min(i,len(self.rows)-1) if self.rows else None);self.save()
    def move(self,d):
        if self.selected is None:return
        self.commit();i=self.selected;j=i+d
        if 0<=j<len(self.rows):self.rows[i],self.rows[j]=self.rows[j],self.rows[i];self.refresh(j);self.save()
    def current(self):
        if self.selected is None:raise ValueError('Select or add a scene first.')
        self.commit();return self.rows[self.selected]
    def media(self,kind):
        s=self.current();types={'image':[('Image','*.png *.jpg *.jpeg *.webp')],'audio':[('Audio','*.wav *.mp3 *.m4a *.ogg')],'video':[('Video','*.mp4 *.mov *.webm *.mkv')]};f=filedialog.askopenfilename(filetypes=types[kind]);
        if f:s[kind]=import_media(self.project,f);self.refresh(self.selected);self.save()
    def preview(self):
        s=self.current()
        if not (s['image'] or s['video']):raise ValueError('Import or generate an image/video first.')
        self.showfile(self.project/(s['video'] or s['image']))
    def draft_storyboard(self):
        text=self.txt(self.idea)
        rows=from_paragraphs(text)
        self.ensure()
        if self.rows and not messagebox.askyesno('Replace timeline','Replace existing scenes with draft scenes?'):return
        self.rows=rows;self.refresh(0);self.save()
        self.status.set(f'Drafted {len(rows)} scenes locally (no model required).')
    def update_character_choices(self):
        if hasattr(self,'character_combo'):
            self.character_combo.configure(values=['None']+[c['name'] for c in self.characters])
    def character_manager(self):
        self.ensure()
        win=tk.Toplevel(self.win);win.title('Reusable characters');win.geometry('500x420');win.transient(self.win)
        body=ttk.Frame(win,padding=12);body.pack(fill='both',expand=True)
        ttk.Label(body,text='Original vector characters; mouths animate from audio loudness.',wraplength=450).pack(anchor='w')
        names=tk.Listbox(body,exportselection=False,height=9);names.pack(fill='both',expand=True,pady=8)
        preview_label=ttk.Label(body);preview_label.pack(pady=2)
        def refresh():
            names.delete(0,'end')
            for c in self.characters:names.insert('end',c['name'])
            self.update_character_choices()
        def show_preview(event=None):
            selection=names.curselection()
            if not selection:return
            from PIL import ImageTk
            photo=ImageTk.PhotoImage(avatar_frame(self.characters[selection[0]],2,size=(130,168)))
            preview_label.configure(image=photo);preview_label.image=photo
        names.bind('<<ListboxSelect>>',show_preview)
        def add():
            name=simpledialog.askstring('New actor','Character name:',parent=win)
            if not name:return
            if any(c['name'].casefold()==name.strip().casefold() for c in self.characters):raise ValueError('Character names must be unique')
            desc=simpledialog.askstring('Actor description','Stable appearance / costume description (optional):',parent=win) or ''
            self.characters.append(character(name,description=desc));refresh();names.selection_set(len(self.characters)-1);show_preview();self.save()
        def edit():
            selection=names.curselection()
            if not selection:return
            item=self.characters[selection[0]]
            desc=simpledialog.askstring('Description','Identity and clothing notes:',initialvalue=item['description'],parent=win)
            if desc is None:return
            item['description']=desc
            color=colorchooser.askcolor(initialcolor=item['shirt'],title='Shirt color',parent=win)[1]
            if color:item['shirt']=color
            validate_character(item);refresh();names.selection_set(selection[0]);show_preview();self.save()
        def remove():
            selection=names.curselection()
            if not selection:return
            actor=self.characters[selection[0]]
            if any(s['character_id']==actor['id'] for s in self.rows):
                raise ValueError('Remove character assignment from every scene first')
            if messagebox.askyesno('Delete character',f'Delete {actor["name"]}?',parent=win):
                self.characters.pop(selection[0]);refresh();self.save()
        bar=ttk.Frame(body);bar.pack(fill='x',pady=6)
        for title,fn in [('Add',add),('Edit appearance',edit),('Remove',remove)]:
            ttk.Button(bar,text=title,command=lambda f=fn:self.guard(f)).pack(side='left',padx=4)
        refresh()
    def extend_scene_to_speech(self,s):
        if not s['audio'] or not s['audio'].endswith('.wav'):return
        with wave.open(str(self.project/s['audio']),'rb') as voice:
            seconds=voice.getnframes()/voice.getframerate()
        proposed=round(max(s['duration'],seconds+0.3),1)
        if proposed>120:
            self.status.set('Voice exceeds 120s; please split this scene before export.')
        else:s['duration']=proposed
    def info(self):self.job('diagnostics')
    def job(self,kind):
        self.ensure();self.save();runtime=ROOT/'runtime/python.exe';worker=ROOT/'studio/worker.py'
        if not runtime.exists():
            if getattr(sys,'frozen',False):raise FileNotFoundError('Bundled runtime absent. Install the full offline package.')
            runtime=Path(sys.executable)
        target=None;task={'kind':kind,'project':str(self.project)};ext={'storyboard':'json','image':'png','voice':'wav','voice_all':'json','video':'mp4','timeline':'mp4','diagnostics':'json'}[kind];out=self.project/(kind+'-'+uuid.uuid4().hex[:10]+'.'+ext)
        if kind=='storyboard':
            if not self.txt(self.idea).strip():raise ValueError('Enter a story idea.')
            task['prompt']=self.txt(self.idea)
            if self.rows and not messagebox.askyesno('Replace timeline','Replace existing scenes with a new AI storyboard?'):return
        elif kind in ('image','voice','video'):
            s=self.current();target=s['id'];task['prompt']=s['dialogue'] if kind=='voice' else s['visual']
            if not task['prompt'].strip():raise ValueError('Enter a prompt or dialogue.')
            if kind in ('image','video') and s['character_id']:
                actor=next(c for c in self.characters if c['id']==s['character_id'])
                task['prompt']+='\nRecurring character (preserve across scenes): '+actor['name']+'. '+actor['description']
        elif kind=='voice_all':
            todo=[s for s in self.rows if s['dialogue'].strip() and not s['audio']]
            if not todo:raise ValueError('No unvoiced scenes with dialogue. Add dialogue or remove an existing audio assignment.')
            task['scenes']=todo
        elif kind=='timeline':
            if not self.rows:raise ValueError('Add at least one scene.')
            task.update(scenes=self.rows,characters=self.characters,width=int(self.res.get().split('x')[0]),height=int(self.res.get().split('x')[1]))
            dest=filedialog.asksaveasfilename(initialdir=self.project,defaultextension='.mp4',filetypes=[('MP4','*.mp4')]);
            if not dest:return
            out=Path(dest)
        task['output']=str(out);jobfile=self.project/('job-'+uuid.uuid4().hex+'.json');jobfile.write_text(json.dumps(task),encoding='utf-8');self.busy=True;self.cancelled=False;self.status.set('Running locally: '+kind);self.cancel.configure(state='normal');[b.configure(state='disabled') for b in self.controls];self.list.configure(state='disabled')
        def work():
            try:
                self.proc=subprocess.Popen([str(runtime),str(worker),str(jobfile)],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));
                if self.cancelled:self.proc.terminate()
                with (self.project/'last-job.log').open('w',encoding='utf-8') as log:
                    for line in self.proc.stdout:log.write(line);log.flush();self.events.put(('progress',line.strip()[:250]))
                code=self.proc.wait();self.events.put(('done',code,out,kind,target))
            except Exception as e:self.events.put(('error',str(e)))
            finally:jobfile.unlink(missing_ok=True)
        threading.Thread(target=work,daemon=True).start()
    def stop(self):
        self.cancelled=True
        if self.proc and self.proc.poll() is None:
            if os.name=='nt':subprocess.Popen(['taskkill','/PID',str(self.proc.pid),'/T','/F'],creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            else:self.proc.terminate()
        self.status.set('Cancelling…')
    def poll(self):
        try:
            while True:
                e=self.events.get_nowait()
                if e[0]=='progress':self.status.set(e[1])
                else:self.finish(e)
        except queue.Empty:pass
        self.win.after(100,self.poll)
    def finish(self,e):
        self.busy=False;self.proc=None;self.cancel.configure(state='disabled');self.list.configure(state='normal');[b.configure(state='normal') for b in self.controls]
        if self.cancelled:self.status.set('Job cancelled.');return
        if e[0]=='error' or e[1]!=0:self.status.set('Failed. '+(e[1] if e[0]=='error' else 'See last-job.log in project folder.'));return
        _,_,out,kind,target=e
        try:
            if kind=='storyboard':self.rows=json.loads(out.read_text(encoding='utf-8'));self.refresh(0);self.save()
            elif kind in ('image','voice','video'):
                s=next(s for s in self.rows if s['id']==target);s[kind if kind!='voice' else 'audio']=out.name
                if kind=='voice':self.extend_scene_to_speech(s)
                self.refresh(self.selected);self.save()
            elif kind=='voice_all':
                changed=json.loads(out.read_text(encoding='utf-8'))
                for s in self.rows:
                    if s['id'] in changed:
                        s['audio']=changed[s['id']];self.extend_scene_to_speech(s)
                self.refresh(self.selected);self.save()
            elif kind=='diagnostics':messagebox.showinfo('System readiness',out.read_text(encoding='utf-8'))
            self.status.set('Saved: '+str(out))
        except Exception as ex:self.status.set('Result integration failed: '+str(ex))
    def close(self):
        if self.busy:messagebox.showinfo('Job running','Cancel the job and wait for it to finish before closing.');return
        try:self.save();self.win.destroy()
        except Exception as e:messagebox.showerror('Save failed',str(e))
if __name__=='__main__':
    root=tk.Tk();Studio(root);root.mainloop()

