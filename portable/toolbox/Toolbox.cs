
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;

sealed partial class Toolbox : Form {
    readonly string root, home, py, ps;
    readonly List<Button> buttons = new List<Button>();
    readonly TextBox log = new TextBox();
    readonly Label status = new Label();
    readonly Panel actions = new Panel();
    bool busy, switchRequested, closingGame;
    OwnedGameJob gameJob;
    string retainedLog;
    Button languageButton;
    static bool English;
    static string L(string zh,string en){return English?en:zh;}
    static bool ReadEnglish(string root){
        try{return File.ReadAllText(Path.Combine(root,"DelusionFix","toolbox-language.txt")).Trim()=="en";}
        catch(IOException){return false;} catch(UnauthorizedAccessException){return false;}
    }
    static readonly string[] Required = {
        "start.ps1","migration.py","update_portable.py",
        "nvidia-shader-heap.ps1","options.ini","framegen-profile.ps1","input-profile.ps1", @"RadioSub\install_subtitles.py"
    };
    Toolbox(string dir) {
        root=dir; home=Path.Combine(root,"DelusionFix");
        py=Path.Combine(home,@"python\python.exe");
        ps=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System),@"WindowsPowerShell\v1.0\powershell.exe");

        Text=L("DelusionFix · 便携工具箱","DelusionFix · Portable Toolbox"); Font=new Font("Microsoft YaHei UI",10);
        StartPosition=FormStartPosition.CenterScreen; MinimumSize=new Size(780,735);
        Size=new Size(940,768); AutoScaleMode=AutoScaleMode.Font;
        BackColor=Bg; ForeColor=Ink; Icon=SystemIcons.Application;
        var top=new TableLayoutPanel{Dock=DockStyle.Fill,Padding=new Padding(24,17,24,15),ColumnCount=1,RowCount=6};
        top.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
        foreach(int h in new[]{92,45,0,24,125,23})
            top.RowStyles.Add(h==0?new RowStyle(SizeType.Percent,100):new RowStyle(SizeType.Absolute,h));
        Controls.Add(top);
        var hero=new TableLayoutPanel{Dock=DockStyle.Fill,Margin=new Padding(0,0,0,4),ColumnCount=2,RowCount=3};
        hero.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
        hero.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,168));
        foreach(int h in new[]{21,43,24})hero.RowStyles.Add(new RowStyle(SizeType.Absolute,h));
        var eyebrow=Caption("DELUSIONFIX  /  WINDOWS",Accent,9,FontStyle.Bold);
        var head=Caption(L("便携工具箱","Portable Toolbox"),Ink,25,FontStyle.Bold);
        var sub=Caption(L("从启动游戏到迁移存档，一个窗口就够了。","Start the game or move saves and settings from one window."),Muted,10);
        hero.Controls.Add(eyebrow,0,0); hero.Controls.Add(head,0,1); hero.Controls.Add(sub,0,2);
        var badge=Caption(L(" NVIDIA  ·  便携版 "," NVIDIA · PORTABLE "),Accent,10,FontStyle.Bold);
        badge.BackColor=Color.FromArgb(32,49,52); badge.TextAlign=ContentAlignment.MiddleCenter;
        badge.Margin=new Padding(15,5,0,5); hero.Controls.Add(badge,1,1);
        languageButton=new Button{Text=English?"简体中文":"English",Dock=DockStyle.Fill,
            Margin=new Padding(15,2,0,1),Padding=new Padding(0),FlatStyle=FlatStyle.Flat,
            BackColor=Surface,ForeColor=Accent,Font=new Font("Microsoft YaHei UI",8)};
        languageButton.FlatAppearance.BorderColor=Color.FromArgb(56,76,88);
        languageButton.Click+=(s,e)=>{
            if(busy)return;
            try{ File.WriteAllText(Path.Combine(root,"DelusionFix","toolbox-language.txt"),English?"zh-Hans":"en",Encoding.ASCII); }
            catch(IOException){} catch(UnauthorizedAccessException){}
            retainedLog=log.Text; switchRequested=true; Close();
        };
        hero.Controls.Add(languageButton,1,2);
        top.Controls.Add(hero,0,0);
        status.AutoEllipsis=true; status.Dock=DockStyle.Fill; status.TextAlign=ContentAlignment.MiddleLeft;
        status.Padding=new Padding(12,0,6,0); status.Margin=new Padding(0,3,0,5);
        status.BackColor=Surface; status.ForeColor=Muted;
        top.Controls.Add(status,0,1);
        actions.Dock=DockStyle.Fill; actions.AutoScroll=true; actions.Margin=new Padding(0); top.Controls.Add(actions,0,2);
        var grid=new TableLayoutPanel{Dock=DockStyle.Top,ColumnCount=3,RowCount=8,AutoSize=true,
            Margin=new Padding(0),GrowStyle=TableLayoutPanelGrowStyle.FixedSize};
        for(int i=0;i<3;i++)grid.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100f/3));
        foreach(int h in new[]{28,61,28,61,28,61,61,61})grid.RowStyles.Add(new RowStyle(SizeType.Absolute,h));
        actions.Controls.Add(grid);
        Section(grid,0,L("01    启动游戏","01    LAUNCH"));
        Section(grid,2,L("02    控制与画面","02    INPUT & DISPLAY"));
        Section(grid,4,L("03    文件与维护","03    FILES & MAINTENANCE"));
        Add(grid,0,L("启动 Series S\n推荐：6–12 GB 显存","Launch Series S\nSuggested: 6–12 GB VRAM"),()=>Launch(false));
        Add(grid,1,L("启动 Series X\n推荐：16 GB 或以上","Launch Series X\nSuggested: 16 GB+ VRAM"),()=>Launch(true));
        Add(grid,2,L("设置游戏目录\n选择游戏本体文件夹","Set game folder\nChoose the game directory"),Configure);
        Add(grid,3,L("键鼠 / 手柄\nGTA5 / 自定义预设","Input mode\nGTA5 / Custom / Controller"),InputMode);
        Add(grid,4,L("帧生成预设\nDLSS / FSR / MVFG","Frame generation\nDLSS / FSR / MVFG"),FrameMode);
        Add(grid,5,L("NVIDIA 着色器堆\n查看或修改驱动配置","NVIDIA shader heap\nView or edit driver settings"),()=>DriverMenu());
        Add(grid,6,L("导出迁移包\n存档、设置与缓存","Export migration ZIP\nSaves, settings & cache"),Export);
        Add(grid,7,L("导入迁移包\n选择或拖入 ZIP","Import migration ZIP\nSelect or drop a ZIP"),()=>Choose(L("导入迁移包","Import migration ZIP"),L("ZIP 文件|*.zip","ZIP files|*.zip"),Import),Import);
        Add(grid,8,L("更新 DelusionFix\n选择或拖入同底包 EXE","Update DelusionFix\nSelect or drop compatible EXE"),()=>Choose(L("选择已解压的 DelusionFix EXE","Choose an extracted DelusionFix EXE"),"DelusionFix EXE|*.exe",Update),Update);
        Add(grid,9,L("安装字幕包\n选择或拖入原始 ZIP","Install subtitles\nSelect or drop the original ZIP"),()=>Choose(L("选择字幕包原始 ZIP","Choose the original subtitle ZIP"),L("ZIP 文件|*.zip","ZIP files|*.zip"),Subtitles),Subtitles);
        Add(grid,10,L("使用说明 / 字幕说明\n在工具箱内查看","Guide / Subtitles\nRead in the toolbox"),ShowGuide);
        Add(grid,11,L("补运行库 DLL\n选择或拖入原版 larp2.zip","Repair runtime DLLs\nSelect or drop original larp2.zip"),()=>Choose(L("选择原版 larp2.zip","Choose the original larp2.zip"),L("ZIP 文件|*.zip","ZIP files|*.zip"),RuntimeZip),RuntimeZip);
        Add(grid,12,L("安装豪华版补丁\n一键安装 DLC 补丁","Install deluxe patch\nInstall DLC patch"),InstallDlc);
        Add(grid,13,TrainerLabel(),ToggleTrainer);
        top.Controls.Add(Caption(L("操作记录","Operation log"),Ink,10,FontStyle.Bold),0,3);
        log.Dock=DockStyle.Fill; log.Multiline=true; log.ReadOnly=true; log.ScrollBars=ScrollBars.Vertical;
        log.Font=new Font("Microsoft YaHei UI",9); log.BackColor=Color.FromArgb(17,24,30);
        log.ForeColor=Ink; log.BorderStyle=BorderStyle.FixedSingle; log.Margin=new Padding(0,1,0,3);
        top.Controls.Add(log,0,4);
        var footer=Caption(L("离线工具箱   ·   不自动更新   ·   导入前会备份旧档","Offline toolbox  ·  No auto-updates  ·  Existing data backed up before import"),Muted,9);
        top.Controls.Add(footer,0,5);
        FormClosing+=(s,e)=>{
            if(gameJob!=null) {
                closingGame=true;
                gameJob.Dispose();
                return;
            }
            if(busy){e.Cancel=true; Say(L("有任务尚未完成，请等任务结束。","A task is still running. Please wait for it to finish."));}
        };
        RefreshStatus(); Say(L("准备就绪。请选择上方功能。","Ready. Choose an action above."));
    }
    static readonly Color Bg=Color.FromArgb(13,19,24), Surface=Color.FromArgb(26,37,47),
        Ink=Color.FromArgb(238,246,249), Muted=Color.FromArgb(165,189,200), Accent=Color.FromArgb(110,226,201);
    static Label Caption(string value,Color color,float size,FontStyle style=FontStyle.Regular){
        return new Label{Text=value,Font=new Font("Microsoft YaHei UI",size,style),ForeColor=color,
            Dock=DockStyle.Fill,Margin=new Padding(0),TextAlign=ContentAlignment.MiddleLeft};
    }
    static void Section(TableLayoutPanel grid,int row,string value){
        var section=Caption(value,Accent,10,FontStyle.Bold);
        section.Margin=new Padding(2,3,0,0);
        grid.Controls.Add(section,0,row); grid.SetColumnSpan(section,3);
    }

    static string Quote(string a) {
        var b=new StringBuilder("\""); int slashes=0;
        foreach(char c in a) {
            if(c=='\\'){slashes++;continue;}
            if(c=='"') b.Append('\\',slashes*2+1);
            else b.Append('\\',slashes);
            slashes=0;b.Append(c);
        }
        b.Append('\\',slashes*2); return b.Append('"').ToString();
    }
    static string Args(string[] values){return String.Join(" ",Array.ConvertAll(values,Quote));}
    string FileIn(string name){return Path.Combine(home,name);}
    string GameDir() {var p=FileIn("game-dir.txt");return File.Exists(p)?File.ReadAllText(p).Trim():"";}
    bool GameReady(){var d=GameDir();return d.Length>0&&File.Exists(Path.Combine(d,"game_scarlett_master.exe"));}
    void RefreshStatus(){
        string current=GameReady()?GameDir():L("未设置或路径无效","Not set or invalid path");
        status.Text=L("游戏目录  /  ","Game folder  /  ")+current+L("      |      输入  /  ","      |      Input  /  ")+InputLabel();
    }
    string ReadProfile(string fn){var p=FileIn(fn);return File.Exists(p)?File.ReadAllText(p).Trim():"";}
    void Add(TableLayoutPanel panel,int n,string title,Action click,Action<string> drop=null,TableLayoutPanel footer=null){
        bool primary=n==0;
        var b=new Button{Text=title,Dock=DockStyle.Fill,Margin=new Padding(2,4,7,5),
            Cursor=Cursors.Hand,UseVisualStyleBackColor=false,FlatStyle=FlatStyle.Flat,
            BackColor=primary?Accent:Surface,ForeColor=primary?Color.FromArgb(14,39,37):Ink,
            TextAlign=ContentAlignment.MiddleLeft,
            Padding=new Padding(11,0,0,0),
            Font=new Font("Microsoft YaHei UI",English?9:10,primary?FontStyle.Bold:FontStyle.Regular)};
        b.FlatAppearance.BorderColor=primary?Accent:Color.FromArgb(56,76,88);
        b.FlatAppearance.MouseOverBackColor=primary?Color.FromArgb(146,243,219):Color.FromArgb(37,57,68);
        b.FlatAppearance.MouseDownBackColor=primary?Color.FromArgb(94,204,179):Color.FromArgb(42,67,79);
        b.Click+=(s,e)=>Guard(click);
        if(drop!=null) {
            b.AllowDrop=true;
            b.DragEnter+=(s,e)=>{if(!busy&&e.Data.GetDataPresent(DataFormats.FileDrop))e.Effect=DragDropEffects.Copy;};
            b.DragDrop+=(s,e)=>Guard(()=>{
                var files=e.Data.GetData(DataFormats.FileDrop) as string[];
                if(files==null||files.Length!=1)throw new ArgumentException(L("一次只能拖入一个文件。","Drop one file at a time."));
                drop(files[0]);
            });
        }
        int row=n<3?1:n<6?3:n<9?5:n<12?6:7;
        panel.Controls.Add(b,n%3,row); buttons.Add(b);
    }
    void Say(string s){if(!IsDisposed)log.AppendText(s+Environment.NewLine);}
    void Post(string s){if(IsHandleCreated&&!IsDisposed)try{BeginInvoke((Action)(()=>Say(s)));}catch(InvalidOperationException){}}
    void Guard(Action a){
        if(busy)return;
        try{a();}catch(Exception ex){Say(L("未完成：","Not completed: ")+ex.Message);}
    }
    bool Confirm(string s){return MessageBox.Show(this,s,Text,MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)==DialogResult.Yes;}
    void Configure(){
        using(var d=new FolderBrowserDialog{Description=L("选择含 game_scarlett_master.exe 的游戏文件夹","Choose the game folder containing game_scarlett_master.exe"),ShowNewFolderButton=false}) {
            if(d.ShowDialog(this)!=DialogResult.OK)return;
            var p=Path.GetFullPath(d.SelectedPath);
            if(!File.Exists(Path.Combine(p,"game_scarlett_master.exe")))throw new IOException(L("所选目录没有 game_scarlett_master.exe。","The selected folder does not contain game_scarlett_master.exe."));
            ReplaceText("game-dir.txt",p,new UTF8Encoding(true)); RefreshStatus(); Say(L("已保存游戏目录。","Game folder saved."));
        }
    }
    void ReplaceText(string name,string value,Encoding enc){
        var p=FileIn(name);var t=p+"."+Guid.NewGuid().ToString("N")+".tmp";
        try{
            File.WriteAllText(t,value+Environment.NewLine,enc);
            if(File.Exists(p))File.Replace(t,p,null);else File.Move(t,p);
        }finally {if(File.Exists(t))File.Delete(t);}
    }
    void PickMode(string title,string file,string[] names,string[] keys){
        using(var d=new Form{Text=title,StartPosition=FormStartPosition.CenterParent,ClientSize=new Size(430,130),FormBorderStyle=FormBorderStyle.FixedDialog,MaximizeBox=false,MinimizeBox=false,Font=Font,BackColor=Bg,ForeColor=Ink}){
            var c=new ComboBox{Left=16,Top=18,Width=396,DropDownStyle=ComboBoxStyle.DropDownList,BackColor=Surface,ForeColor=Ink,FlatStyle=FlatStyle.Flat};
            c.Items.AddRange(names);c.SelectedIndex=Math.Max(0,Array.IndexOf(keys,ReadProfile(file)));
            var ok=new Button{Text=L("保存","Save"),DialogResult=DialogResult.OK,Left=234,Top=70,Width=86};
            var cancel=new Button{Text=L("取消","Cancel"),DialogResult=DialogResult.Cancel,Left=326,Top=70,Width=86};
            d.Controls.AddRange(new Control[]{c,ok,cancel});d.AcceptButton=ok;d.CancelButton=cancel;
            if(d.ShowDialog(this)==DialogResult.OK) {
                ReplaceText(file,keys[c.SelectedIndex],Encoding.ASCII);
                RefreshStatus();Say(L("已保存：","Saved: ")+c.SelectedItem+L("。下次启动生效。",". Takes effect on next launch."));
            }
        }
    }
    void FrameMode(){PickMode(L("帧生成预设","Frame generation preset"),"framegen-profile.txt",new[]{L("使用 F10 设置","Use F10 settings"),L("DLSS 2 倍","DLSS 2×"),L("FSR 2 倍","FSR 2×"),L("MVFG 3 倍（FSR 超分）","MVFG 3× (FSR upscaling)"),L("关闭帧生成","Disable frame generation")},new[]{"default","dlss2","fsr2","mvfg3","off"});}

    const string EnglishGuide=@"DelusionFix v1.6.0 | Windows NVIDIA 8 GB

GET STARTED
1. Fully extract the package and run the toolbox beside the DelusionFix folder. Click English or 简体中文 at the top right to switch the toolbox language. This does not change the game menus, subtitles, or messages printed by external scripts.
2. Set the folder of your own game installation containing game_scarlett_master.exe. Start with Series S on 6–12 GB of VRAM; Series X may suit 16 GB or more. The first run needs shader pre-warming. AMD and Intel GPUs require a compatible release.
3. F1 toggles borderless fullscreen. F6 or F9 opens the performance panel in the included local build; it is off by default. Use F9 if the custom HUD cannot read a counter in this upstream build. F10 opens game settings. Series S uses 1920×1080 by default in this package.

INPUT AND DISPLAY
Choose a GTA5 preset, controller, or custom keyboard and mouse layout. In the GTA5 preset, the controller's Y action maps to F. Edit Custom lets you change bindings, mouse sensitivity, vertical look and scroll directions. Enter NONE to unbind a key. Custom bindings are kept when switching modes and apply on the next start. Some game prompts may still show controller icons.
Frame generation depends on your graphics hardware and LARP build. Preset changes take effect on the next start. The performance panel's frame-generation rate is the rate frames are submitted, not the display refresh rate.

MIGRATION AND UPDATES
Close the game and stop pre-warming. In the old toolbox choose Export migration ZIP. In the new toolbox choose Import migration ZIP and select or drop the ZIP. The importer backs up data it replaces. Incompatible pipeline caches are skipped; other matching data is still restored.
Update DelusionFix accepts only files verified compatible with this exact base. For stock LARP, an unverified EXE, or a different shader set, use the matching full package and import only the compatible data. Repair runtime DLLs accepts the expected original larp2.zip and does not update LARP.
The NVIDIA shader heap is an optional driver setting, not a texture budget; confirm before changing it.

SUBTITLES
Download the original author's ZIP and leave it compressed:
https://pan.quark.cn/s/fa800162560c?pwd=69Lf
Extraction code: 69Lf
File: GameSub-2.2.2-2.2.4-完整包-含数据库-20261206-r2.zip (about 2.46 GB).
Exit the game, then select or drop the ZIP on Install subtitles. The installer checks the original archive; allow about 10 GB free for setup. Subtitle data is stored separately in the local profile and is not bundled.
Restart the game after installation. Subtitles are on by default. Use F2 for subtitle position, font size, alignment and timing, or F5 to toggle subtitles and view the confirmation. The pack covers supported radio, lyrics, NPC and police audio.

Credit: liusihang / Veyra LocalizationPlus (subtitles), LARP contributors (runtime), 喵喵 (portable package).
";
    void ShowGuide(){
        var file=Path.Combine(root,"使用说明.txt");
        if(!File.Exists(file))throw new FileNotFoundException(L("缺少使用说明.txt，请完整解压便携包。","The guide is missing. Extract the complete portable package."));
        var body=English?EnglishGuide:File.ReadAllText(file,Encoding.UTF8);
        using(var dialog=new Form{Text=L("使用说明 / 字幕说明","Guide / Subtitles"),ClientSize=new Size(752,600),MinimumSize=new Size(650,450),
            StartPosition=FormStartPosition.CenterParent,BackColor=Bg,ForeColor=Ink,Font=Font}){
            var pane=new TableLayoutPanel{Dock=DockStyle.Fill,ColumnCount=1,RowCount=3,Padding=new Padding(16)};
            pane.RowStyles.Add(new RowStyle(SizeType.Absolute,40));pane.RowStyles.Add(new RowStyle(SizeType.Percent,100));pane.RowStyles.Add(new RowStyle(SizeType.Absolute,49));
            pane.Controls.Add(Caption(L("使用说明   /   字幕说明","Guide / Subtitles"),Accent,14,FontStyle.Bold),0,0);
            var content=new RichTextBox{Dock=DockStyle.Fill,Text=body,ReadOnly=true,DetectUrls=false,BackColor=Surface,ForeColor=Ink,
                Font=new Font("Microsoft YaHei UI",10),BorderStyle=BorderStyle.None,WordWrap=true,ScrollBars=RichTextBoxScrollBars.Vertical};
            pane.Controls.Add(content,0,1);
            var bar=new FlowLayoutPanel{Dock=DockStyle.Fill,WrapContents=false,Padding=new Padding(0,5,0,0)};
            var first=DialogButton(L("回到开头","Back to top"));var captions=DialogButton(L("跳到字幕章节","Go to subtitles"));var copy=DialogButton(L("复制链接和提取码","Copy link & code"));var done=DialogButton(L("关闭","Close"));
            first.Click+=(s,e)=>{content.Focus();content.Select(0,0);content.ScrollToCaret();};
            captions.Click+=(s,e)=>{
                int at=content.Text.IndexOf(L("字幕下载与安装","SUBTITLES"),StringComparison.Ordinal);
                if(at>=0){content.Focus();content.Select(at,0);content.ScrollToCaret();}
            };
            var url=System.Text.RegularExpressions.Regex.Match(body,@"https://pan\.quark\.cn/[^\s]+");
            var pwd=System.Text.RegularExpressions.Regex.Match(body,L(@"提取码：([a-zA-Z0-9]+)",@"Extraction code: ([a-zA-Z0-9]+)"));
            copy.Enabled=url.Success&&pwd.Success;
            copy.Click+=(s,e)=>{
                try{Clipboard.SetText(url.Value+"\r\n"+L("提取码：","Extraction code: ")+pwd.Groups[1].Value);copy.Text=L("已复制","Copied");}
                catch(System.Runtime.InteropServices.ExternalException){copy.Text=L("剪贴板正忙","Clipboard busy");}
            };
            done.DialogResult=DialogResult.OK;bar.Controls.AddRange(new Control[]{first,captions,copy,done});
            pane.Controls.Add(bar,0,2); dialog.Controls.Add(pane);dialog.CancelButton=done;
            dialog.ShowDialog(this);
        }
    }

    void Launch(bool x){
        if(!GameReady()){Configure();if(!GameReady())return;}
        var a=new List<string>{"-NoProfile","-ExecutionPolicy","Bypass","-File",FileIn("start.ps1")};
        if(x)a.Add("-SeriesX");
        a.Add("-ToolboxOwned");
        Run(x?L("启动 Series X","Launch Series X"):L("启动 Series S","Launch Series S"),ps,a.ToArray(),null,true);
    }
    void DriverMenu(){
        if(!Confirm(L("打开 NVIDIA 驱动设置窗口？这里只打开菜单；写入前仍会要求确认，可能需要管理员权限。","Open the NVIDIA driver settings menu? Applying a change still requires confirmation and may need administrator access.")))return;
        Process.Start(new ProcessStartInfo(ps,Args(new[]{"-NoProfile","-NoExit","-ExecutionPolicy","Bypass","-File",FileIn("nvidia-shader-heap.ps1")})){UseShellExecute=true,WorkingDirectory=home});
        Say(L("已打开 NVIDIA 着色器堆菜单。","Opened the NVIDIA shader heap menu."));
    }
    static string SelectFile(string path,string extension){
        var p=Path.GetFullPath(path);
        if(!File.Exists(p)||!String.Equals(Path.GetExtension(p),extension,StringComparison.OrdinalIgnoreCase))throw new IOException(L("请选择有效的 ","Choose a valid ")+extension+L(" 文件。"," file."));
        return p;
    }
    void Choose(string title,string types,Action<string> action){
        using(var d=new OpenFileDialog{Title=title,Filter=types,CheckFileExists=true,Multiselect=false}){
            if(d.ShowDialog(this)==DialogResult.OK)action(d.FileName);
        }
    }
    void Export(){
        using(var d=new SaveFileDialog{Filter=L("ZIP 文件|*.zip","ZIP files|*.zip"),AddExtension=true,DefaultExt="zip",FileName=L("DelusionFix-迁移-","DelusionFix-migration-")+DateTime.Now.ToString("yyyyMMdd-HHmmss")+".zip",OverwritePrompt=true}){
            if(d.ShowDialog(this)!=DialogResult.OK)return;
            if(File.Exists(d.FileName))throw new IOException(L("为保留原备份，请换一个文件名。","Choose a new file name to keep the existing backup."));
            RunPy(L("导出存档 / 设置 / 缓存","Export saves / settings / cache"),"migration.py",null,"export",d.FileName);
        }
    }
    void Import(string p){
        p=SelectFile(p,".zip");
        if(Confirm(L("导入会替换目标包内有匹配项的整组数据，原数据会先备份。请确认已退出游戏和预热。继续？","Import replaces each matching data group after backing it up. Close the game and stop pre-warming before continuing. Continue?")))
            RunPy(L("导入迁移包","Import migration ZIP"),"migration.py","YES","import",p);
    }
    void Update(string p){
        p=SelectFile(p,".exe");
        if(Confirm(L("只换已经核实与本底包兼容的 DelusionFix EXE，不换着色器或运行库。LARP 原版或其他分支请用对应整包，再导入迁移包。确认已退出游戏？","Only verified DelusionFix executables for this base can be applied. For stock LARP or a different branch, use its full package and import a migration ZIP. Exit the game before continuing.")))
            RunPy(L("更新 DelusionFix EXE","Update DelusionFix EXE"),"update_portable.py",p);
    }
    string TrainerLabel(){
        bool on=File.Exists(FileIn(@"mods\ghst-trainer.dll"));
        bool off=File.Exists(FileIn(@"mods\ghst-trainer.dll.disabled"));
        if(on==off)return L("Ghost 修改器\n状态异常，请检查文件","Ghost trainer\nCheck trainer files");
        return on ? L("Ghost 修改器：已开启\n点击关闭","Ghost trainer: ON\nClick to disable")
                  : L("Ghost 修改器：已关闭\n点击开启","Ghost trainer: OFF\nClick to enable");
    }
    void ToggleTrainer(){
        var running=Process.GetProcessesByName("larp");
        try{if(running.Length>0)throw new IOException(L("请先退出游戏，再切换修改器。","Exit the game before changing the trainer."));}
        finally{foreach(var p in running)p.Dispose();}
        var enabled=FileIn(@"mods\ghst-trainer.dll"); var disabled=enabled+".disabled";
        bool on=File.Exists(enabled), off=File.Exists(disabled);
        if(on==off)throw new IOException(L("修改器文件缺失或存在两份，请检查 mods。","Trainer file missing or duplicated; check mods."));
        if(on){
            var binCopy=FileIn(@"bin\mods\ghst-trainer.dll");
            var globalCopy=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),@"larp\mods\ghst-trainer.dll");
            if(File.Exists(binCopy)||File.Exists(globalCopy))throw new IOException(L("其他位置还有 Ghost 修改器，关闭前请先处理：","Another trainer copy exists; disable it first: ")+(File.Exists(binCopy)?binCopy:globalCopy));
        }
        File.Move(on?enabled:disabled,on?disabled:enabled);
        buttons[13].Text=TrainerLabel();
        Say(on?L("Ghost 修改器已关闭，下次启动生效。","Ghost trainer disabled for next launch."):
               L("Ghost 修改器已开启，下次启动生效。","Ghost trainer enabled for next launch."));
    }
    void InstallDlc(){
        var running=Process.GetProcessesByName("larp");
        try{if(running.Length>0)throw new IOException(L("请先关闭游戏，再安装补丁。","Close the game before installing the patch."));}
        finally{foreach(var p in running)p.Dispose();}
        var target=FileIn(@"bin\larp.exe");
        if(!File.Exists(target)||!File.Exists(FileIn("patch_larp.py")))throw new FileNotFoundException(L("找不到程序或补丁脚本。","Executable or patch script missing."));
        RunPy(L("安装豪华版补丁","Install deluxe patch"),"patch_larp.py",null,target);
    }
    void Subtitles(string p){RunPy(L("安装字幕","Install subtitles"),"RadioSub\\install_subtitles.py",null,SelectFile(p,".zip"));}
    void RuntimeZip(string p){
        p=SelectFile(p,".zip");
        if(Confirm(L("只接受预期的原版 larp2.zip，修复会更换包内运行库。继续？","Repair replaces the bundled runtime files and accepts only the expected original larp2.zip. Continue?")))
            RunPy(L("修复运行库","Repair runtime"),"migration.py",null,"runtime",p);
    }
    void RunPy(string label,string script,string input,params string[] values){
        if(!File.Exists(py))throw new FileNotFoundException(L("缺少 DelusionFix\\python\\python.exe，请按说明准备 Python。","DelusionFix\\python\\python.exe is missing. Follow the Python setup in the guide."));
        var a=new List<string>{"-B","-X","utf8",FileIn(script)};a.AddRange(values);Run(label,py,a.ToArray(),input);
    }
    async void Run(string label,string exe,string[] values,string input,bool ownGame=false){
        busy=true; languageButton.Enabled=false; foreach(var b in buttons)b.Enabled=false;
        Say(L("开始：","Starting: ")+label);
        OwnedGameJob owned=null;
        try{
            if(ownGame){owned=new OwnedGameJob();gameJob=owned;}
            var info=new ProcessStartInfo(exe,Args(values)){WorkingDirectory=home,UseShellExecute=false,
                CreateNoWindow=true,RedirectStandardInput=true,RedirectStandardOutput=true,RedirectStandardError=true,
                StandardOutputEncoding=Encoding.UTF8,StandardErrorEncoding=Encoding.UTF8};
            info.EnvironmentVariables["PYTHONIOENCODING"]="utf-8";
            int result=await Task.Run(()=>{
                using(var p=new Process{StartInfo=info}){
                    p.OutputDataReceived+=(s,e)=>{if(e.Data!=null)Post(e.Data);};
                    p.ErrorDataReceived+=(s,e)=>{if(e.Data!=null)Post(e.Data);};
                    p.Start();
                    if(owned!=null)try{owned.Assign(p);}catch{try{if(!p.HasExited)p.Kill();}catch(InvalidOperationException){}throw;}
                    p.BeginOutputReadLine();p.BeginErrorReadLine();
                    using(var stdin=new StreamWriter(p.StandardInput.BaseStream,new UTF8Encoding(false))){
                        if(owned!=null)stdin.WriteLine("LARP_TOOLBOX_OWNED"); else if(input!=null)stdin.WriteLine(input);
                    }
                    p.WaitForExit();return p.ExitCode;
                }
            });
            Say(result==0?L("已完成：","Completed: ")+label:L("未完成：","Not completed: ")+label+L("（退出码 "," (exit code ")+result+"）");
        }catch(Exception ex){Say(L("未完成：","Not completed: ")+ex.Message);}
        finally{if(owned!=null){owned.Dispose();gameJob=null;}busy=false;if(!closingGame&&!IsDisposed){languageButton.Enabled=true;foreach(var b in buttons)b.Enabled=true;RefreshStatus();}}
    }
    [STAThread] static int Main(string[] args){
        string root=AppDomain.CurrentDomain.BaseDirectory;
        Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false);
        bool check=Array.IndexOf(args,"--check")>=0;
        English=ReadEnglish(root);
        foreach(var f in Required){
            if(!File.Exists(Path.Combine(root,"DelusionFix",f))){
                if(check)return 2;
                MessageBox.Show(L("请把此 EXE 放在完整便携包根目录，与 DelusionFix 文件夹并排。\n缺少：","Place this EXE in the portable package root, beside the DelusionFix folder.\nMissing: ")+f,L("DelusionFix 便携工具箱","DelusionFix Portable Toolbox"));return 2;
            }
        }
        if(check){
            foreach(bool english in new[]{false,true}){
                English=english;
                using(var app=new Toolbox(root)){
                    if(!CustomCheck() || KeyLabelsEn.Length!=KeysSpec.Length || app.buttons.Count!=14
                        || !app.buttons[12].Text.StartsWith(L("安装豪华版补丁","Install deluxe patch"))
                        || !app.buttons[13].Text.StartsWith(L("Ghost 修改器","Ghost trainer"))
                        || !app.buttons[10].Text.StartsWith(L("使用说明 / 字幕说明","Guide / Subtitles"))
                        || !app.buttons[11].Text.StartsWith(L("补运行库 DLL","Repair runtime DLLs"))
                        || !app.buttons[7].Text.StartsWith(L("导入迁移包","Import migration ZIP"))
                        || !app.buttons[9].Text.StartsWith(L("安装字幕包","Install subtitles"))
                        || app.languageButton.Text!=(english?"简体中文":"English")
                        || !File.Exists(Path.Combine(root,"使用说明.txt")) || !EnglishGuide.Contains("SUBTITLES")
                        ||Quote(@"C:\a b\")!="\"C:\\a b\\\\\""||Quote("&%路径")!="\"&%路径\"")return 3;
                }
            }
            return 0;
        }
        string oldLog=null;
        while(true){
            using(var app=new Toolbox(root)){
                if(oldLog!=null){app.log.Text=oldLog;app.log.SelectionStart=app.log.TextLength;app.log.ScrollToCaret();}
                Application.Run(app);
                if(!app.switchRequested)break;
                oldLog=app.retainedLog; English=!English;
            }
        }
        return 0;
    }
}
