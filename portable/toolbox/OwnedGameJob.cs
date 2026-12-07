using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Runtime.InteropServices;

sealed class OwnedGameJob : IDisposable {
    [StructLayout(LayoutKind.Sequential)]
    struct Basic {
        public long PerProcessTime, PerJobTime;
        public uint Flags;
        public UIntPtr MinimumWorkingSet, MaximumWorkingSet;
        public uint ActiveProcessLimit;
        public UIntPtr Affinity;
        public uint Priority, Scheduling;
    }
    [StructLayout(LayoutKind.Sequential)]
    struct Io {
        public ulong ReadOperations, WriteOperations, OtherOperations;
        public ulong ReadBytes, WriteBytes, OtherBytes;
    }
    [StructLayout(LayoutKind.Sequential)]
    struct Limits {
        public Basic BasicLimits;
        public Io IoCounters;
        public UIntPtr ProcessMemory, JobMemory, PeakProcessMemory, PeakJobMemory;
    }
    [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern IntPtr CreateJobObject(IntPtr security, string name);
    [DllImport("kernel32.dll", SetLastError=true)]
    static extern bool SetInformationJobObject(IntPtr job, int kind, ref Limits info, uint size);
    [DllImport("kernel32.dll", SetLastError=true)]
    static extern bool AssignProcessToJobObject(IntPtr job, IntPtr process);
    [DllImport("kernel32.dll", SetLastError=true)]
    static extern bool CloseHandle(IntPtr handle);

    readonly object sync=new object();
    IntPtr handle;
    public OwnedGameJob() {
        handle=CreateJobObject(IntPtr.Zero,null);
        if(handle==IntPtr.Zero)throw new Win32Exception();
        var limits=new Limits();
        limits.BasicLimits.Flags=0x00002000;
        if(!SetInformationJobObject(handle,9,ref limits,(uint)Marshal.SizeOf(typeof(Limits)))) {
            int error=Marshal.GetLastWin32Error();
            Dispose();
            throw new Win32Exception(error);
        }
    }
    public void Assign(Process p) {
        lock(sync) {
            if(handle==IntPtr.Zero)throw new ObjectDisposedException("OwnedGameJob");
            if(!AssignProcessToJobObject(handle,p.Handle))throw new Win32Exception();
        }
    }
    public void Dispose() {
        lock(sync) {
            if(handle!=IntPtr.Zero) { CloseHandle(handle); handle=IntPtr.Zero; }
        }
    }
}