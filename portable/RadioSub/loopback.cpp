#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <mmdeviceapi.h>
#include <audioclient.h>
#include <audioclientactivationparams.h>
#include <wrl.h>
#include <wrl/implements.h>
#include <cstdio>
#include <cstdlib>
#include <vector>
using Microsoft::WRL::ComPtr;
using Microsoft::WRL::RuntimeClass;
using Microsoft::WRL::RuntimeClassFlags;
using Microsoft::WRL::ClassicCom;
using Microsoft::WRL::FtmBase;
struct Completion : RuntimeClass<RuntimeClassFlags<ClassicCom>, IActivateAudioInterfaceCompletionHandler, FtmBase> {
    HANDLE done = CreateEventW(nullptr, TRUE, FALSE, nullptr);
    HRESULT result = E_PENDING;
    ComPtr<IAudioClient> client;
    ~Completion() { if(done) CloseHandle(done); }
    STDMETHODIMP ActivateCompleted(IActivateAudioInterfaceAsyncOperation* op) override {
        ComPtr<IUnknown> unk; HRESULT actual=E_FAIL;
        result=op->GetActivateResult(&actual,&unk);
        if(SUCCEEDED(result)) result=actual;
        if(SUCCEEDED(result)) result=unk.As(&client);
        SetEvent(done);
        return S_OK;
    }
};
int fail(const char* step,HRESULT hr){ std::fprintf(stderr,"%s: 0x%08lx\n",step,(unsigned long)hr); return 1; }
int wmain(int n,wchar_t** a){
    if(n!=2) return 2;
    wchar_t* tail=nullptr; unsigned long pid=std::wcstoul(a[1],&tail,10);
    if(!pid||!tail||*tail) return 2;
    HANDLE target=OpenProcess(SYNCHRONIZE,FALSE,pid);
    if(!target) return fail("open target",HRESULT_FROM_WIN32(GetLastError()));
    HRESULT hr=CoInitializeEx(nullptr,COINIT_MULTITHREADED);
    if(FAILED(hr)) return fail("COM",hr);
    auto cb=Microsoft::WRL::Make<Completion>();
    if(!cb||!cb->done) return fail("activation event",E_OUTOFMEMORY);
    AUDIOCLIENT_ACTIVATION_PARAMS ap{};
    ap.ActivationType=AUDIOCLIENT_ACTIVATION_TYPE_PROCESS_LOOPBACK;
    ap.ProcessLoopbackParams.TargetProcessId=pid;
    ap.ProcessLoopbackParams.ProcessLoopbackMode=PROCESS_LOOPBACK_MODE_INCLUDE_TARGET_PROCESS_TREE;
    PROPVARIANT pv{}; pv.vt=VT_BLOB; pv.blob.cbSize=sizeof(ap); pv.blob.pBlobData=reinterpret_cast<BYTE*>(&ap);
    ComPtr<IActivateAudioInterfaceAsyncOperation> operation;
    hr=ActivateAudioInterfaceAsync(VIRTUAL_AUDIO_DEVICE_PROCESS_LOOPBACK,__uuidof(IAudioClient),&pv,cb.Get(),&operation);
    if(FAILED(hr)) return fail("activate",hr);
    if(WaitForSingleObject(cb->done,8000)!=WAIT_OBJECT_0) return fail("activation timed out",E_FAIL);
    if(FAILED(cb->result)) return fail("activation result",cb->result);
    WAVEFORMATEX f{}; f.wFormatTag=WAVE_FORMAT_PCM; f.nChannels=2; f.nSamplesPerSec=44100;
    f.wBitsPerSample=16; f.nBlockAlign=4; f.nAvgBytesPerSec=f.nSamplesPerSec*f.nBlockAlign;
    DWORD flags=AUDCLNT_STREAMFLAGS_LOOPBACK|AUDCLNT_STREAMFLAGS_EVENTCALLBACK|AUDCLNT_STREAMFLAGS_AUTOCONVERTPCM;
    hr=cb->client->Initialize(AUDCLNT_SHAREMODE_SHARED,flags,200000,0,&f,nullptr);
    if(FAILED(hr)) return fail("initialize capture",hr);
    HANDLE ready=CreateEventW(nullptr,FALSE,FALSE,nullptr);
    if(!ready) return fail("capture event",HRESULT_FROM_WIN32(GetLastError()));
    hr=cb->client->SetEventHandle(ready); if(FAILED(hr)) return fail("set event",hr);
    ComPtr<IAudioCaptureClient> cap;
    hr=cb->client->GetService(IID_PPV_ARGS(&cap)); if(FAILED(hr)) return fail("capture service",hr);
    hr=cb->client->Start(); if(FAILED(hr)) return fail("start",hr);
    HANDLE handles[2]={target,ready}; HANDLE dst=GetStdHandle(STD_OUTPUT_HANDLE);
    std::fprintf(stderr,"process loopback ready\n"); std::fflush(stderr);
    for(;;){
        DWORD reason=WaitForMultipleObjects(2,handles,FALSE,500);
        if(reason==WAIT_OBJECT_0) break;
        if(reason==WAIT_TIMEOUT) continue;
        if(reason!=WAIT_OBJECT_0+1) return fail("capture wait",HRESULT_FROM_WIN32(GetLastError()));
        UINT32 queued=0;
        while(SUCCEEDED(hr=cap->GetNextPacketSize(&queued))&&queued){
            BYTE* p=nullptr; UINT32 frames=0; DWORD packetFlags=0;
            hr=cap->GetBuffer(&p,&frames,&packetFlags,nullptr,nullptr);
            if(FAILED(hr)) return fail("capture packet",hr);
            DWORD bytes=frames*f.nBlockAlign, sent=0;
            std::vector<BYTE> zero;
            if(packetFlags&AUDCLNT_BUFFERFLAGS_SILENT){zero.resize(bytes);p=zero.data();}
            BOOL ok=bytes?WriteFile(dst,p,bytes,&sent,nullptr):TRUE;
            cap->ReleaseBuffer(frames);
            if(!ok||sent!=bytes){cb->client->Stop();return 0;}
        }
        if(FAILED(hr)) return fail("packet size",hr);
    }
    cb->client->Stop();
    CloseHandle(ready); CloseHandle(target);
    return 0;
}

