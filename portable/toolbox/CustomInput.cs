
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using System.Windows.Forms;
sealed partial class Toolbox {
    const string CustomFile="controls.custom.ini";
    static readonly string[][] KeysSpec={
        new[]{"向前","move_up","W","moveup"},new[]{"向后","move_down","S","movedown"},
        new[]{"向左","move_left","A","moveleft"},new[]{"向右","move_right","D","moveright"},
        new[]{"冲刺 / 手柄 A","sprint","SHIFT","a"},new[]{"确认 / 手柄 A","confirm","ENTER"},
        new[]{"跳跃 / 手柄 X","jump","SPACE","x"},new[]{"换弹 / 手柄 B","reload","R","b"},
        new[]{"返回 / 手柄 B","cancel","BACKSPACE"},new[]{"上车 / 下车（Y）","enter_vehicle","F","y"},
        new[]{"互动","interact","E"},new[]{"武器轮盘（LB）","weapon_wheel","TAB","lb"},
        new[]{"掩体（RB）","cover","Q","rb"},new[]{"蹲伏（LS）","crouch","CTRL","ls"},
        new[]{"向后看（RS）","look_behind","C","rs"},new[]{"切换视角","view","V","back","select"},
        new[]{"暂停菜单","menu","ESC","start"},new[]{"地图键","map","M"},
        new[]{"瞄准备用键（LT）","aim_key","Z","lt"},new[]{"开火备用键（RT）","shoot_key","X","rt"},
        new[]{"方向键 · 上","dpad_up","UP","dpadup"},new[]{"方向键 · 下","dpad_down","DOWN","dpaddown"},
        new[]{"方向键 · 左","dpad_left","LEFT","dpadleft"},new[]{"方向键 · 右","dpad_right","RIGHT","dpadright"}
    };
    static readonly string[] KeyLabelsEn={"Move forward","Move backward","Move left","Move right","Sprint / A","Confirm / A","Jump / X","Reload / B","Back / B","Enter / exit vehicle (Y)","Interact","Weapon wheel (LB)","Cover (RB)","Crouch (LS)","Look behind (RS)","Switch camera","Pause menu","Map","Alternate aim (LT)","Alternate fire (RT)","D-pad up","D-pad down","D-pad left","D-pad right"};
    static string KeyLabel(int i){return English?KeyLabelsEn[i]:KeysSpec[i][0];}
    static readonly string[] KeyChoices=MakeKeyChoices();
    static string[] MakeKeyChoices(){
        var o=new List<string>();foreach(char c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")o.Add(c.ToString());
        o.AddRange(new[]{"SHIFT","CTRL","ALT","SPACE","TAB","ENTER","ESC","BACKSPACE","UP","DOWN","LEFT","RIGHT",
            "CAPSLOCK","INSERT","DELETE","HOME","END","PAGEUP","PAGEDOWN","MOUSE3","MOUSE4","MOUSE5","NONE"});
        return o.ToArray();
    }
    string InputLabel(){
        switch(ReadProfile("input-profile.txt")){case "custom":return L("自定义键鼠","Custom keyboard and mouse");case "gta5":return L("GTA5 键鼠","GTA5 keyboard and mouse");default:return L("手柄","Controller");}
    }
    static Dictionary<string,string> ReadIni(string raw){
        var d=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
        foreach(var line in raw.Split('\n')){
            var clean=line.TrimStart('\uFEFF').Split(';','#')[0];int eq=clean.IndexOf('=');
            if(eq>0)d[clean.Substring(0,eq).Trim()]=clean.Substring(eq+1).Trim();
        }
        return d;
    }
    static string Existing(Dictionary<string,string> v,string[] row){
        string s;for(int j=3;j<row.Length;j++){if(v.TryGetValue(row[j],out s))return s;}
        return v.TryGetValue(row[1],out s)?s:row[2];
    }
    static string NormalizeKeys(string raw){
        var keys=raw.ToUpperInvariant().Trim().Split(',');
        if(keys.Length>3||keys.Length==0)throw new FormatException(L("每项可填 1–3 个键，用英文逗号隔开；不绑定用 NONE。","Enter 1–3 keys separated by commas. Use NONE to unbind."));
        for(int i=0;i<keys.Length;i++){
            keys[i]=keys[i].Trim();
            if(Array.IndexOf(KeyChoices,keys[i])<0)throw new FormatException(L("不支持该键：","Unsupported key: ")+keys[i]+L("。请从下拉列表选择。",". Choose a key from the list."));
            if(keys[i]=="NONE"&&keys.Length!=1)throw new FormatException(L("NONE 不能与其他键一起用。","NONE cannot be combined with other keys."));
        }
        return String.Join(", ",keys);
    }
    static string ComposeIni(string old,string[] values,decimal sens,bool invert,bool wheel){
        var keyset=new HashSet<string>(StringComparer.OrdinalIgnoreCase){"sensitivity","invert_y","wheel_invert"};
        foreach(var row in KeysSpec){keyset.Add(row[1]);for(int i=3;i<row.Length;i++)keyset.Add(row[i]);}
        var result=new StringBuilder("; LARP Toolbox custom mouse and keyboard profile\r\n");
        foreach(var raw in old.Split('\n')){
            var line=raw.TrimEnd('\r');int eq=line.IndexOf('=');
            if(eq>0 && keyset.Contains(line.Substring(0,eq).Trim().TrimStart('\uFEFF')))continue;
            if(line==" ; LARP Toolbox custom mouse and keyboard profile".TrimStart()||String.IsNullOrWhiteSpace(line))continue;
            result.AppendLine(line);
        }
        for(int i=0;i<KeysSpec.Length;i++){
            try{string normalized=NormalizeKeys(values[i]);if((i<4||i==18||i==19)&&normalized.IndexOf(',')>=0)throw new FormatException(L("此项只支持一个键。","This action accepts only one key."));result.AppendLine(KeysSpec[i][1]+" = "+normalized);}
            catch(FormatException e){throw new FormatException(KeyLabel(i)+L("：",": ")+e.Message);}
        }
        result.AppendLine("sensitivity = "+sens.ToString("0.00",CultureInfo.InvariantCulture));
        result.AppendLine("invert_y = "+(invert?"1":"0"));
        result.AppendLine("wheel_invert = "+(wheel?"1":"0"));
        return result.ToString();
    }
    Button DialogButton(string label){
        var b=new Button{Text=label,Width=137,Height=34,FlatStyle=FlatStyle.Flat,BackColor=Surface,ForeColor=Ink,Margin=new Padding(4)};
        b.FlatAppearance.BorderColor=Color.FromArgb(65,90,98);return b;
    }
    void InputMode(){
        using(var d=new Form{Text=L("键鼠 / 手柄","Keyboard / Controller"),StartPosition=FormStartPosition.CenterParent,ClientSize=new Size(550,200),MinimumSize=new Size(535,215),BackColor=Bg,ForeColor=Ink,Font=Font}){
            var layout=new TableLayoutPanel{Dock=DockStyle.Fill,ColumnCount=1,RowCount=3,Padding=new Padding(14)};
            layout.RowStyles.Add(new RowStyle(SizeType.Absolute,35));layout.RowStyles.Add(new RowStyle(SizeType.Absolute,42));layout.RowStyles.Add(new RowStyle(SizeType.Percent,100));
            layout.Controls.Add(Caption(L("当前模式： ","Current mode: ")+InputLabel(),Accent,11,FontStyle.Bold),0,0);
            layout.Controls.Add(Caption(L("GTA5 与自定义互不覆盖，切回手柄也会保留自定义键位。","Switching presets or returning to a controller keeps your custom bindings."),Muted,10),0,1);
            var bar=new FlowLayoutPanel{Dock=DockStyle.Fill};
            var gta=DialogButton(L("启用 GTA5 键鼠","Use GTA5 preset"));var ctrl=DialogButton(L("切回手柄","Use controller"));var edit=DialogButton(L("编辑自定义…","Edit custom…"));
            bar.Controls.AddRange(new Control[]{gta,ctrl,edit});layout.Controls.Add(bar,0,2);d.Controls.Add(layout);
            gta.Click+=(s,e)=>{Guard(()=>ChangeInput("gta5"));d.Close();};
            ctrl.Click+=(s,e)=>{Guard(()=>ChangeInput("controller"));d.Close();};
            edit.Click+=(s,e)=>{if(EditCustom(d))d.Close();};
            d.ShowDialog(this);
        }
    }
    void ChangeInput(string name){ReplaceText("input-profile.txt",name,Encoding.ASCII);RefreshStatus();Say(L("已保存：","Saved: ")+InputLabel()+L("。下次启动生效。",". Takes effect on next launch."));}
    bool EditCustom(IWin32Window owner){
        var path=FileIn(CustomFile); string raw=File.Exists(path)?File.ReadAllText(path):"";
        var current=ReadIni(raw);
        bool saved=false; string val; decimal existing=1m;
        if(current.TryGetValue("sensitivity",out val))decimal.TryParse(val,NumberStyles.Number,CultureInfo.InvariantCulture,out existing);
        existing=Math.Max(0.10m,Math.Min(5m,existing));
        using(var d=new Form{Text=L("编辑自定义键鼠","Edit custom bindings"),StartPosition=FormStartPosition.CenterParent,ClientSize=new Size(730,610),
            MinimumSize=new Size(650,540),BackColor=Bg,ForeColor=Ink,Font=Font}){
            var rows=new TableLayoutPanel{Dock=DockStyle.Fill,ColumnCount=1,RowCount=4,Padding=new Padding(14)};
            rows.RowStyles.Add(new RowStyle(SizeType.Absolute,39));rows.RowStyles.Add(new RowStyle(SizeType.Percent,100));
            rows.RowStyles.Add(new RowStyle(SizeType.Absolute,48));rows.RowStyles.Add(new RowStyle(SizeType.Absolute,48));
            rows.Controls.Add(Caption(L("自定义键鼠  /  从 GTA5 默认键位开始，可逐项修改","Custom bindings / Starts from the GTA5 defaults"),Accent,12,FontStyle.Bold),0,0);
            var scroll=new Panel{Dock=DockStyle.Fill,AutoScroll=true,BackColor=Surface};
            var grid=new TableLayoutPanel{Dock=DockStyle.Top,ColumnCount=2,AutoSize=true,Padding=new Padding(12)};
            grid.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,55));grid.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,45));
            var fields=new List<ComboBox>();
            for(int i=0;i<KeysSpec.Length;i++){
                grid.RowStyles.Add(new RowStyle(SizeType.Absolute,34));
                grid.Controls.Add(Caption(KeyLabel(i),Ink,10),0,i);
                var c=new ComboBox{Dock=DockStyle.Fill,DropDownStyle=ComboBoxStyle.DropDown,BackColor=Bg,ForeColor=Ink,FlatStyle=FlatStyle.Flat};
                c.Items.AddRange(KeyChoices);c.Text=Existing(current,KeysSpec[i]);fields.Add(c);grid.Controls.Add(c,1,i);
            }
            scroll.Controls.Add(grid);rows.Controls.Add(scroll,0,1);
            var options=new FlowLayoutPanel{Dock=DockStyle.Fill,Padding=new Padding(0,7,0,0),WrapContents=false};
            var se=new NumericUpDown{Width=74,DecimalPlaces=2,Increment=0.05m,Minimum=0.10m,Maximum=5m,Value=existing,BackColor=Surface,ForeColor=Ink};
            var inv=new CheckBox{Text=L("反转垂直视角","Invert vertical look"),AutoSize=true,ForeColor=Ink,Checked=current.TryGetValue("invert_y",out val)&&val=="1"};
            var wheel=new CheckBox{Text=L("反转滚轮","Invert scroll wheel"),AutoSize=true,ForeColor=Ink,Checked=current.TryGetValue("wheel_invert",out val)&&val=="1"};
            options.Controls.AddRange(new Control[]{new Label{Text=L("鼠标灵敏度","Mouse sensitivity"),AutoSize=true,ForeColor=Muted,Margin=new Padding(4,6,4,0)},se,inv,wheel});
            rows.Controls.Add(options,0,2);
            var bar=new FlowLayoutPanel{Dock=DockStyle.Fill,FlowDirection=FlowDirection.RightToLeft};
            var ok=DialogButton(L("保存并启用","Save and enable"));ok.BackColor=Accent;ok.ForeColor=Bg;
            var reset=DialogButton(L("恢复默认键位","Reset bindings"));var cancel=DialogButton(L("取消","Cancel"));cancel.DialogResult=DialogResult.Cancel;
            bar.Controls.AddRange(new Control[]{ok,cancel,reset});rows.Controls.Add(bar,0,3);
            reset.Click+=(s,e)=>{for(int i=0;i<fields.Count;i++)fields[i].Text=KeysSpec[i][2];se.Value=1m;inv.Checked=false;wheel.Checked=false;};
            ok.Click+=(s,e)=>{
                try{
                    var keys=fields.ConvertAll<string>(c=>c.Text).ToArray();
                    string prepared=ComposeIni(raw,keys,se.Value,inv.Checked,wheel.Checked);
                    ReplaceText(CustomFile,prepared,new UTF8Encoding(false));ChangeInput("custom");saved=true;d.Close();
                }catch(Exception err){MessageBox.Show(d,err.Message,L("没有保存","Not saved"),MessageBoxButtons.OK,MessageBoxIcon.Warning);}
            };
            d.Controls.Add(rows);d.CancelButton=cancel;d.ShowDialog(owner);
        }
        return saved;
    }
    static bool CustomCheck(){
        var vals=new List<string>();foreach(var row in KeysSpec)vals.Add(row[2]);
        vals[9]="g";
        var s=ComposeIni("y = Q\nkeyboard_driving = 1\n",vals.ToArray(),1.25m,true,false);
        var v=ReadIni(s);
        if(v.ContainsKey("y")||v["enter_vehicle"]!="G"||v["keyboard_driving"]!="1"||v["sensitivity"]!="1.25")return false;
        try{NormalizeKeys("F4");return false;}catch(FormatException){}
        return NormalizeKeys("mouse4, g")=="MOUSE4, G";
    }
}
