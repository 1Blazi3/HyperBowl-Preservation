#define DIRECTDRAW_VERSION 0x0700
#define DIRECT3D_VERSION 0x0700
#define NOMINMAX
#include <windows.h>
#include <gdiplus.h>
#include <ddraw.h>
#include <d3d.h>
#include <algorithm>
#include <atomic>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>
#include <mutex>
#include "game_config.h"
#include "live_switch.h"
#include "graphics_quality.h"
#include "display_outputs.h"
#include "loading_layout.h"
#include "window_mode.h"
#include "texture_clamp.h"
#pragma comment(lib,"dxguid.lib")
#pragma comment(linker,"/EXPORT:PauseSettings=_PauseSettings@12")
using namespace std;
static filesystem::path gameDirectory(){
    static const auto directory=[] {
        wchar_t image[32768];
        DWORD length=GetModuleFileNameW(nullptr,image,static_cast<DWORD>(size(image)));
        if(!length || length>=size(image))return filesystem::path{};
        return filesystem::path(wstring(image,length)).parent_path();
    }();
    return directory;
}
struct Mode { string group,size; };
struct Menu {
 vector<Mode> modes;
 enum Row { Aspect, Resolution, Window, Display, Layout, Quality, RowCount };
 int index=0,row=Aspect;
 unsigned frame=0; bool active=false,settingsSelected=false;
 string message,stored;
 bool qualityAvailable=false,qualityPage=false,qualitySaved=false;
 bool fake=false,savedFake=false;
 bool windowAvailable=false,windowed=false,savedWindowed=false;
 vector<displayOutputs::Output> outputs;
 int outputIndex=0,savedOutput=0;
 int qualityRow=0,aaChoice=-1,afChoice=-1;
 int savedAA=-1,savedAF=-1;
 bool hudLimited=false;
 bool visibleRow(int item)const{
    if(item==Window)return windowAvailable;
    if(item==Display)return outputs.size()>1;
    if(item==Quality)return qualityAvailable;
    return true;
 }
 vector<unsigned> layouts()const{
    unsigned w=0,h=0;
    sscanf_s(modes[index].size.c_str(),"%ux%u",&w,&h);
    vector<unsigned> result{0};
    if(w*3==h*4)result.push_back(1);
    if(w*3>h*4)result.push_back(2);
    return result;
 }
 bool enabledRow(int item)const{
    return visibleRow(item)&&(item!=Layout||layouts().size()>1);
 }
 void loadQuality(bool loadWindow=false){
    quality::Config config;
    hudLimited=live::limitHudWidth.load();
    qualityAvailable=config.load(gameDirectory()/"dgVoodoo.conf");
    windowAvailable=qualityAvailable&&config.hasWindowMode();
    if(loadWindow)savedFake=fake=config.fake;
    if(loadWindow)savedWindowed=windowed=windowAvailable&&config.isWindowed();
    if(!qualityAvailable)return;
    savedAA=aaChoice=quality::selected(quality::aa,config.text.substr(config.aaValue.start,config.aaValue.length),-1);
    savedAF=afChoice=quality::selected(quality::af,config.text.substr(config.afValue.start,config.afValue.length),-1);
 }
 bool qualityKey(int k){
    if(k==VK_ESCAPE){
        qualityPage=false;
        refreshDirtyMessage();
    }else if(k==VK_UP||k==VK_DOWN){
        qualityRow=(qualityRow+(k==VK_UP?2:1))%3;
    }else if(k==VK_LEFT||k==VK_RIGHT){
        if(qualityRow==2)hudLimited=!hudLimited;
        else{
            int& choice=qualityRow==0?aaChoice:afChoice;
            int count=static_cast<int>(qualityRow==0?quality::aa.size():quality::af.size());
            choice=choice<0?(k==VK_LEFT?count-1:0):(choice+count+(k==VK_LEFT?-1:1))%count;
        }
        message=aaChoice!=savedAA||afChoice!=savedAF||hudLimited!=live::limitHudWidth.load()
            ?"Unsaved changes":"";
    }else if(k==VK_RETURN){
        if(hudLimited!=live::limitHudWidth.load()){
            if(!gameConfig::saveDisplayKeys(gameDirectory()/"HyperBowl.ini",L"HUDWidth",
                                            hudLimited?L"16:9":L"full")){
                message="Could not save HUD width";
                return true;
            }
            live::limitHudWidth.store(hudLimited);
            message="HUD width applied";
        }
        if(aaChoice==savedAA&&afChoice==savedAF)return true;
        quality::Config config;
        if(config.save(gameDirectory()/"dgVoodoo.conf",
                       aaChoice==savedAA?-1:aaChoice,afChoice==savedAF?-1:afChoice)){
            savedAA=aaChoice;
            savedAF=afChoice;
            qualitySaved=true;
            message="Saved. Restart HyperBowl to apply";
        }else message="Could not save graphics settings";
    }
    return true;
 }
 void load(){
    modes.clear();
    loadQuality(true);
    outputs.clear();
    outputIndex=savedOutput=0;
    quality::Config config;
    if(windowAvailable&&
       config.load(gameDirectory()/"dgVoodoo.conf")&&config.hasOutput()){
        outputs=displayOutputs::enumerate();
        const auto adapter=config.text.substr(config.adapterValue.start,config.adapterValue.length);
        const auto output=config.text.substr(config.outputValue.start,config.outputValue.length);
        for(size_t i=1;i<outputs.size();++i){
            const bool sameAdapter=outputs[i].adapter==adapter||(adapter=="all"&&outputs[i].adapter=="1");
            if(sameAdapter&&outputs[i].output==output)outputIndex=static_cast<int>(i);
        }
        savedOutput=outputIndex;
    }
    qualityPage=false;
    auto choices=gameConfig::choices(gameDirectory()/"HyperBowl.ini");
    auto* app=live::field<unsigned char*>(live::image(),0x163da4);
    auto* renderer=app?live::field<unsigned char*>(app,0x94):nullptr;
    if(!renderer)return;
    const auto activeMode=live::currentChoice(renderer);
    choices.emplace(activeMode.width,activeMode.height);
    for(auto [w,h]:choices){
        if(live::supported(w,h))
            modes.push_back({gameConfig::group(w,h),gameConfig::label(w,h)});
    }
    if(modes.empty())return;
    const auto aspectOrder=[](const string& group){
        if(group=="4:3")return 0;
        if(group=="16:10")return 1;
        if(group=="16:9")return 2;
        if(group=="21:9")return 3;
        if(group=="32:9")return 4;
        if(group=="3:4")return 5;
        if(group=="9:16")return 6;
        if(group=="9:21")return 7;
        if(group=="1:1")return 8;
        return 9;
    };
    stable_sort(modes.begin(),modes.end(),[&](const Mode& left,const Mode& right){
        const int a=aspectOrder(left.group),b=aspectOrder(right.group);
        return a==b?left.group<right.group:a<b;
    });
    index=0;
    const auto activeSize=gameConfig::label(activeMode.width,activeMode.height);
    for(int i=0;i<(int)modes.size();++i)if(modes[i].size==activeSize)index=i;
    frame=activeMode.frame;
    row=0; active=true; stored=value(); message="";
 }
 string value()const{return (frame==2?"Fitted ":frame?"Frame ":"")+modes[index].size;}
 void refreshDirtyMessage(){
    message=value()!=stored||(windowAvailable&&(windowed!=savedWindowed||fake!=savedFake))||outputIndex!=savedOutput
        ?"Unsaved changes":"";
 }
 void save(){
    if(!gameConfig::save(gameDirectory()/"HyperBowl.ini",modes[index].size,frame)){
        message="Could not save settings";return;
    }
    stored=value();
 }
 int key(int k,int paused){
    if(k==VK_F5)return 0;
    if(!active){
        const int first=paused<=3?1:4;
        const int last=paused<=3?3:5;
        const bool previous=k==VK_UP||k==VK_LEFT;
        const bool next=k==VK_DOWN||k==VK_RIGHT;
        if(settingsSelected && k==VK_RETURN){
            load();return 1;
        }
        if(settingsSelected && (previous||next)){
            settingsSelected=false;
            return 1+(previous?last:first);
        }
        if((previous&&paused==first)||(next&&paused==last)){
            settingsSelected=true;return 1;
        }
        if(k==VK_ESCAPE)settingsSelected=false;
        return 0;
    }
    if(qualityPage)return qualityKey(k);
    if(k==VK_ESCAPE){active=false;return true;}
    if(k==VK_RETURN){
        if(openPrompt()&&qualityAvailable){
            loadQuality();
            qualityPage=qualityAvailable;
            qualityRow=0;
            message.clear();
        }
        return true;
    }
    if(k==VK_UP||k==VK_DOWN){
        do {row=(row+(k==VK_UP?RowCount-1:1))%RowCount;} while(!enabledRow(row));
    }
    if(k==VK_LEFT||k==VK_RIGHT){
        int step=k==VK_LEFT?-1:1,n=(int)modes.size();
        if(row==Window){const int mode=((windowed?2:fake?0:1)+3+step)%3;
            windowed=mode==2;
            if(!windowed)fake=mode==0;
            refreshDirtyMessage();return true;}
        if(row==Display){
            const int count=static_cast<int>(outputs.size());
            outputIndex=(outputIndex+count+step)%count;
            refreshDirtyMessage();return true;
        }
        if(row==Quality)return true;
        if(row==Layout){
            auto options=layouts();
            auto i=find(options.begin(),options.end(),frame)-options.begin();
            frame=options[(i+step+options.size())%options.size()];
        }
        else{
            int i=index;
            do {i=(i+n+step)%n;}
            while(i!=index && ((modes[i].group==modes[index].group)==(row==Aspect)));
            index=i;
            const auto options=layouts();
            if(find(options.begin(),options.end(),frame)==options.end())frame=0;
        }
        refreshDirtyMessage();
    }
    return true;
 }
 struct Hit {RECT rect; int action;};
 vector<Hit> targets;
 int width=0,height=0,page=0,pressed=-1;
 bool mouseNavigation=false;
 bool openPrompt()const{return !qualityPage&&row==Quality&&!mouseNavigation;}
 void paint(HDC dc,int w,int h,int paused){
    width=w;height=h;
    page=active?(qualityPage?4:3):(paused<=3?1:2);
    targets.clear();
    int cx=w/2,cy=h/2;
    int uiHeight=std::min(h,2*w);
    auto px=[=](int v){return MulDiv(v,uiHeight,720);};
    auto box=[&](int l,int t,int r,int b,COLORREF color){
        RECT rect={cx+px(l),cy+px(t),cx+px(r),cy+px(b)};
        HBRUSH brush=CreateSolidBrush(color);FillRect(dc,&rect,brush);DeleteObject(brush);
    };
    auto text=[&](int x,int y,int sz,const string& s,COLORREF col,UINT align=TA_CENTER){
        HFONT font=CreateFontA(-px(sz),0,0,0,FW_BOLD,TRUE,0,0,DEFAULT_CHARSET,0,0,ANTIALIASED_QUALITY,0,"Arial Narrow");
        auto old=SelectObject(dc,font);
        SetTextAlign(dc,align|TA_TOP);SetTextColor(dc,col);SetBkMode(dc,TRANSPARENT);
        TextOutA(dc,cx+px(x),cy+px(y),s.c_str(),(int)s.size());
        SelectObject(dc,old);DeleteObject(font);
    };
    int state=SaveDC(dc);
    const auto gold=RGB(255,215,99), ice=RGB(213,228,250), white=RGB(250,252,255);
    const auto muted=RGB(163,185,218), shadow=RGB(11,15,27);
    if(!active){
        const bool full=paused<=3;
        const int first=full?1:4, count=full?3:2;
        const char* fullLabels[]={"RETURN TO GAME","QUIT TO LOBBY","EXIT HYPERBOWL","DISPLAY SETTINGS"};
        const char* shortLabels[]={"RETURN TO LOBBY","EXIT HYPERBOWL","DISPLAY SETTINGS"};
        const auto labels=full?fullLabels:shortLabels;
        const int start=full?-111:-84;
        for(int i=0;i<=count;++i){
            const int y=start+44*i;
            targets.push_back({{-112,y-6,112,y+31},i==count?0:first+i});
            const bool selected=i==count?settingsSelected:(!settingsSelected && paused==first+i);
            text(1,y+1,24,labels[i],shadow);
            text(0,y,24,labels[i],selected?gold:muted);
        }
    }else if(qualityPage){
        text(0,-132,26,"GRAPHICS OPTIONS",gold);
        const char* labels[]={"Anti-aliasing","Anisotropic filtering","HUD width"};
        const char* values[]={aaChoice<0?"Custom":quality::aa[aaChoice].label,
                              afChoice<0?"Custom":quality::af[afChoice].label,
                              hudLimited?"16:9 max":"Full width"};
        for(int i=0;i<3;++i){
            const int y=-90+32*i;
            targets.push_back({{-151,y-5,151,y+25},i});
            const bool selected=qualityRow==i;
            if(selected)box(-151,y+4,-148,y+24,gold);
            text(-139,y,18,labels[i],selected?gold:ice,TA_LEFT);
            const string value=values[i];
            text(145,y,18,selected?"< "+value+" >":value,selected?gold:white,TA_RIGHT);
        }
    }else{
        text(0,-132,26,"DISPLAY SETTINGS",gold);

        const string labels[]={"Aspect ratio","Resolution","Window mode","Display","Layout","Graphics options"};
        const string values[]={modes[index].group,modes[index].size,windowed?"Windowed":fake?"Borderless":"Fullscreen",
                               outputs.empty()?"Default":outputs[outputIndex].label,
                               frame==2?"Fitted borders":frame?"Original frame":"Full play area","Open  >"};
        int visibleIndex=0;
        for(int i=0;i<RowCount;i++){
            if(!visibleRow(i))continue;
            const int y=windowAvailable?-99+24*visibleIndex:qualityAvailable?-91+28*visibleIndex:-86+33*visibleIndex;
            ++visibleIndex;
            const bool selected=i==row;
            const bool enabled=enabledRow(i);
            if(enabled)targets.push_back({{-151,y-3,151,y+21},i});
            if(selected)box(-151,y+4,-148,y+24,gold);
            text(-139,y,17,labels[i],selected?gold:(enabled?ice:muted),TA_LEFT);
            text(145,y,17,selected&&i!=Quality?"< "+values[i]+" >":values[i],
                 selected?gold:(enabled?white:muted),TA_RIGHT);
        }
    }
    if(active){
        const bool hasDisplay=visibleRow(Display);
        const int applyY=hasDisplay?125:119,backY=hasDisplay?143:139;
        targets.push_back({{-130,applyY-2,130,backY-2},10});
        targets.push_back({{-60,backY-2,60,backY+17},11});
        const bool opensQuality=openPrompt();
        if(!message.empty())text(0,qualityPage?44:hasDisplay?105:windowAvailable?21:qualityAvailable?13:4,15,message,gold);
        text(0,hasDisplay?125:119,15,opensQuality?"ENTER   OPEN":"ENTER   APPLY",ice);
        text(0,hasDisplay?143:139,15,"ESC   BACK",ice);
    }
    RestoreDC(dc,state);
 }
};
static void trace(const char* event,int value){
    #ifdef HYPERBOWL_DIAGNOSTICS
    ofstream out(gameDirectory()/"PauseSettings.log",ios::app);
    out<<event<<" "<<hex<<(unsigned int)value<<"\n";
    #endif
}
static Menu menu;
static recursive_mutex guard;
static bool displayShortcuts=false;
// The renderer can minimize a desktop window during deactivation.
// Keep explicit minimize commands and fullscreen transitions intact.
static LRESULT CALLBACK windowActivation(int code,WPARAM target,LPARAM detail){
    const HWND hwnd=code==HCBT_MINMAX?windowMode::desktopWindow():nullptr;
    if(hwnd&&!windowMode::minimizeFullscreen&&
       reinterpret_cast<HWND>(target)==hwnd&&
       GetForegroundWindow()!=hwnd&&!windowMode::explicitMinimize){
        const auto action=LOWORD(detail);
        if(action==SW_MINIMIZE||action==SW_SHOWMINIMIZED||action==SW_SHOWMINNOACTIVE)
            return 1;
    }
    return CallNextHookEx(nullptr,code,target,detail);
}
// Convert a physical client point to the same 720-unit space used by Menu::paint.
static bool menuPoint(HWND hwnd,POINT& pt){
    RECT bounds{};
    if(!windowMode::imageRect(hwnd,menu.width,menu.height,bounds)||!PtInRect(&bounds,pt))return false;
    const int w=bounds.right-bounds.left,h=bounds.bottom-bounds.top;
    int scale=std::min(h,2*w);
    if(scale<=0)return false;
    pt.x=MulDiv(pt.x-bounds.left-w/2,720,scale);
    pt.y=MulDiv(pt.y-bounds.top-h/2,720,scale);
    return true;
}

static void pauseMouse(MSG& msg){
    const UINT event=msg.message;
    if(event<WM_MOUSEMOVE||event>WM_MBUTTONDBLCLK)return;
    if(!msg.hwnd||msg.hwnd!=windowMode::gameWindow())return;
    lock_guard<recursive_mutex> lock(guard);
    if(!menu.width||GetForegroundWindow()!=msg.hwnd)return;
    auto* app=live::field<unsigned char*>(live::image(),0x163da4);
    if(!app)return;
    // Use the same pause controller getter and setter as the keyboard hook.
    auto* controller=app+0x20;
    const int state=reinterpret_cast<int(__thiscall*)(void*)>(live::image()+0x77c0)(controller);
    if(state<1||state>5)return;
    POINT pt=msg.pt;
    // dgVoodoo can translate message coordinates into render pixels.
    CURSORINFO cursor{sizeof(cursor)};
    if(windowMode::windowActive&&GetCursorInfo(&cursor))pt=cursor.ptScreenPos;
    const bool right=event>=WM_RBUTTONDOWN&&event<=WM_RBUTTONDBLCLK;
    const bool middle=event>=WM_MBUTTONDOWN&&event<=WM_MBUTTONDBLCLK;
    const bool click=event==WM_LBUTTONUP||event==WM_RBUTTONUP||event==WM_MBUTTONUP;
    if(event!=WM_MOUSEMOVE)msg.message=WM_NULL;
    if(event==WM_LBUTTONDBLCLK||event==WM_RBUTTONDBLCLK||event==WM_MBUTTONDBLCLK){menu.pressed=-1;return;}
    int target=-1;
    if(right)target=11;
    else if(middle){
        if(!menu.active)return;
        target=10;
    }else if(menuPoint(msg.hwnd,pt)){
        for(const auto& hit:menu.targets)
            if(PtInRect(&hit.rect,pt)){target=hit.action;break;}
    }
    if(menu.active){
        menu.mouseNavigation=true;
        // Gaps and footer buttons leave the last highlighted row selected.
    }
    if(event==WM_LBUTTONDOWN||event==WM_RBUTTONDOWN||event==WM_MBUTTONDOWN){
        menu.pressed=target;
        return;
    }
    if(click){
        const int pressed=menu.pressed;
        menu.pressed=-1;
        if(pressed!=target)return;
    }
    if(target<0)return;
    int key=VK_RETURN;
    if(right)key=VK_ESCAPE;
    else if(!menu.active){
        if(menu.page!=(state<=3?1:2))return;
        menu.settingsSelected=target==0;
        if(target&&target!=state)
            reinterpret_cast<void(__thiscall*)(void*,int)>(live::image()+0x7840)(controller,target);
    }else{
        if(menu.page!=(menu.qualityPage?4:3))return;
        if(target==11)key=VK_ESCAPE;
        else if(target!=10){
            if(menu.qualityPage)menu.qualityRow=target;
            else menu.row=target;
            if(menu.qualityPage||target!=Menu::Quality)key=pt.x<0?VK_LEFT:VK_RIGHT;
            else if(click)menu.mouseNavigation=false;
        }
    }
    if(click){
        msg.message=WM_KEYUP;
        msg.wParam=key;
        msg.lParam=0xc0000001u|(MapVirtualKeyW(key,MAPVK_VK_TO_VSC)<<16);
    }
}

static LRESULT CALLBACK displayKeys(int code,WPARAM removed,LPARAM input){
    static bool altEnterHeld=false;
    if(code==HC_ACTION&&removed==PM_REMOVE){
        auto& msg=*reinterpret_cast<MSG*>(input);
        if(msg.message==WM_KEYUP&&msg.hwnd==windowMode::gameWindow()){
            lock_guard<recursive_mutex> lock(guard);
            menu.mouseNavigation=false;
        }
        pauseMouse(msg);
        if(msg.hwnd==windowMode::gameWindow()&&msg.wParam==VK_RETURN){
            if(msg.message==WM_SYSKEYDOWN&&(msg.lParam&(1L<<29))){
                if(!(msg.lParam&(1L<<30)))altEnterHeld=true;
                msg.message=WM_NULL;
            }else if((msg.message==WM_SYSKEYUP||msg.message==WM_KEYUP)&&altEnterHeld){
                altEnterHeld=false;
                PostMessageW(msg.hwnd,windowMode::toggleFullscreen,0,0);
                msg.message=WM_NULL;
            }
        }
    }
    return CallNextHookEx(nullptr,code,removed,input);
}
static bool savedWindowMode(){
    const auto folder=gameDirectory();
    
    quality::Config config;
    return config.load(folder/"dgVoodoo.conf")&&config.isWindowed();
}
struct DisplayResult {
    const char* message;
    bool applied=false;
    bool windowChanged=false;
    bool outputSaved=false;

};

static DisplayResult applyDisplay(live::Choice choice,bool changeWindow,bool windowed,
                                  const displayOutputs::Output* output,int fake=-1){
    DisplayResult result{};
    const auto folder=gameDirectory();
    const auto configPath=folder/"dgVoodoo.conf";
    quality::Config original;
    bool configEdited=false;
    if(changeWindow){
        if(!original.load(configPath)||!original.hasWindowMode())
            return {"Could not read display settings"};
        quality::Config edited;
        if(!edited.saveDisplay(configPath,true,windowed,nullptr,nullptr,fake))
            return {"Could not save display settings"};
        configEdited=true;
        if(!windowed)windowMode::releaseStyle();
    }
    const auto restoreConfig=[&]{
        if(configEdited&&!original.write(configPath))return false;
        configEdited=false;
        return true;
    };
    const bool borderless=changeWindow?(!windowed&&(fake<0?original.fake:fake!=0)):windowMode::borderless;
    windowMode::holdAcrossReset(windowed,borderless);
    result.message=live::apply(choice,
                               configEdited,configEdited?std::function<bool()>(restoreConfig):nullptr);
    result.applied=strcmp(result.message,"Resolution applied")==0;
    if(!result.applied&&strcmp(result.message,"Resolution already active")!=0){
        if(!restoreConfig())result.message="Unable to restore the previous window settings";
        windowMode::holdAcrossReset(false,false);
        if(windowMode::borderless||savedWindowMode())windowMode::attach();
        return result;
    }
    result.windowChanged=changeWindow;
    if(displayShortcuts&&changeWindow){
        windowMode::borderless=borderless;
        windowMode::minimizeFullscreen=!windowed&&!windowMode::borderless;
    }
    if(changeWindow)result.message=windowed?"Windowed mode applied":borderless?"Borderless mode applied":"Fullscreen mode applied";
    if((windowed||borderless)&&result.applied)windowMode::attach();
    if(output){
        // Keep the active monitor until startup, including across graphics resets.
        quality::Config edited;
        result.outputSaved=edited.saveDisplay(configPath,false,windowed,output->adapter.c_str(),output->output.c_str());
        result.message=result.outputSaved?"Display saved. Restart to switch":"Could not save display";
    }
    return result;
}
static unsigned liveGeneration=0;
// Windows reports preferred sizes before rotation. Match the selected
// desktop source and turn the preferred mode into desktop coordinates.
static live::Choice nativeDisplay(){
    quality::Config config;
    if(config.load(gameDirectory()/"dgVoodoo.conf")&&config.hasOutput()){
        const auto adapter=config.text.substr(config.adapterValue.start,config.adapterValue.length);
        const auto output=config.text.substr(config.outputValue.start,config.outputValue.length);
        if(output!="default"){
            for(const auto& item:displayOutputs::enumerate()){
                if(item.output==output&&(item.adapter==adapter||(adapter=="all"&&item.adapter=="1"))){
                    windowMode::outputMonitor=item.monitor;
                    break;
                }
            }
        }
    }
    if(!windowMode::outputMonitor)
        windowMode::outputMonitor=MonitorFromPoint(POINT{},MONITOR_DEFAULTTOPRIMARY);
    MONITORINFOEXW monitor{};
    monitor.cbSize=sizeof(monitor);
    GetMonitorInfoW(windowMode::outputMonitor,&monitor);
    DEVMODEW desktop{};
    desktop.dmSize=sizeof(desktop);
    EnumDisplaySettingsW(monitor.szDevice[0]?monitor.szDevice:nullptr,ENUM_CURRENT_SETTINGS,&desktop);
    live::Choice fallback{desktop.dmPelsWidth,desktop.dmPelsHeight,0};
    UINT32 np=0,nm=0;
    if(GetDisplayConfigBufferSizes(QDC_ONLY_ACTIVE_PATHS,&np,&nm)!=ERROR_SUCCESS)return fallback;
    vector<DISPLAYCONFIG_PATH_INFO> paths(np);
    vector<DISPLAYCONFIG_MODE_INFO> modes(nm);
    if(QueryDisplayConfig(QDC_ONLY_ACTIVE_PATHS,&np,paths.data(),&nm,modes.data(),nullptr)!=ERROR_SUCCESS)return fallback;
    for(UINT32 i=0;i<np;++i){
        const auto& path=paths[i];
        const auto index=path.sourceInfo.modeInfoIdx;
        if(index>=nm||modes[index].infoType!=DISPLAYCONFIG_MODE_INFO_TYPE_SOURCE)continue;
        const auto pos=modes[index].sourceMode.position;
        if(pos.x!=monitor.rcMonitor.left||pos.y!=monitor.rcMonitor.top)continue;
        DISPLAYCONFIG_TARGET_PREFERRED_MODE preferred{};
        preferred.header={DISPLAYCONFIG_DEVICE_INFO_GET_TARGET_PREFERRED_MODE,sizeof(preferred),
                          path.targetInfo.adapterId,path.targetInfo.id};
        if(DisplayConfigGetDeviceInfo(&preferred.header)!=ERROR_SUCCESS)continue;
        const auto rotation=path.targetInfo.rotation;
        if(rotation==DISPLAYCONFIG_ROTATION_ROTATE90||rotation==DISPLAYCONFIG_ROTATION_ROTATE270)
            swap(preferred.width,preferred.height);
        return {preferred.width,preferred.height,0};
    }
    return fallback;
}

// dgVoodoo enumerates modes for the configured output. The INI and Windows
// mode lists also include sizes available only on other monitors.
static HRESULT WINAPI collectMode(DDSURFACEDESC2* desc,void* context){
    if(desc->ddpfPixelFormat.dwRGBBitCount==16&&
       !gameConfig::group(desc->dwWidth,desc->dwHeight).empty())
        static_cast<set<gameConfig::Size>*>(context)->emplace(desc->dwWidth,desc->dwHeight);
    return DDENUMRET_OK;
}

static set<gameConfig::Size> startupModes(){
    auto module=GetModuleHandleW(L"DDraw.dll");
    if(!module)return {};
    auto create=reinterpret_cast<decltype(&DirectDrawCreateEx)>(GetProcAddress(module,"DirectDrawCreateEx"));
    Microsoft::WRL::ComPtr<IDirectDraw7> dd;
    if(!create||FAILED(create(nullptr,reinterpret_cast<void**>(dd.GetAddressOf()),IID_IDirectDraw7,nullptr)))
        return {};
    set<gameConfig::Size> modes;
    if(FAILED(dd->EnumDisplayModes(0,nullptr,&modes,collectMode)))return {};
    return modes;
}

static bool chooseStartup(live::Choice requested,live::Choice native,const string& layout,
                          const set<gameConfig::Size>& modes,const function<bool(live::Choice)>& select){
    set<gameConfig::Size> tried;
    const live::Choice candidates[]={requested,native,{1920,1080,0},{800,600,0}};
    for(auto target:candidates){
        const auto w=target.width,h=target.height;
        if(gameConfig::group(w,h).empty()||!tried.emplace(w,h).second)continue;
        if(!modes.empty()&&!modes.count({w,h}))continue;
        if(layout=="fitted"&&w*3>h*4)target.frame=2;
        if(layout=="original"&&w*3==h*4)target.frame=1;
        if(select(target))return true;
    }
    return false;
}

// Called once before WinMain. Every subsystem sees the selected dimensions
// on its first read. No device reset or late descriptor replacement.
static int startupDisplay(){
    auto base=live::image();
    if(reinterpret_cast<uintptr_t>(base)!=0x400000)return 0;
    const live::Choice initial{live::field<unsigned>(base,0x683be),
                               live::field<unsigned>(base,0x683c7),live::activeLayout()};
    auto selected=initial;
    auto select=[&](live::Choice target){
        if(!target.width||!target.height)return false;
        if(initial.width==target.width&&initial.height==target.height&&initial.frame==target.frame)return true;
        live::Bytes previous,next;
        if(!live::selectProfiles(initial,target,previous,next)||!live::applyProfile(previous,next))return false;
        selected=target;
        return true;
    };
    const auto path=gameDirectory()/"HyperBowl.ini";
    textureClamp::load(path);
    live::limitHudWidth.store(gameConfig::read(path,L"HUDWidth")=="16:9");
    const auto resolution=gameConfig::read(path,L"Resolution");
    const auto layout=gameConfig::read(path,L"Layout");
    const auto native=nativeDisplay();
    auto target=native;
    unsigned w=0,h=0;
    if(gameConfig::size(resolution,w,h)&&gameConfig::choices(path).count({w,h}))target={w,h,0};
    chooseStartup(target,native,layout,startupModes(),select);
    #ifdef HYPERBOWL_DIAGNOSTICS
    ofstream out(gameDirectory()/"PauseSettings.log",ios::app);
    out<<"Startup before WinMain "<<selected.width<<"x"<<selected.height<<" layout "<<selected.frame<<"\n";
    #endif
    return 0;
}
static void toggleWindowMode(){
    auto* app=live::field<unsigned char*>(live::image(),0x163da4);
    auto* renderer=app?live::field<unsigned char*>(app,0x94):nullptr;
    if(!renderer||!live::field<int>(app,0xc))return;
    const bool windowed=!savedWindowMode();
    const auto result=applyDisplay(live::currentChoice(renderer),true,windowed,nullptr);
    std::lock_guard<std::recursive_mutex> lock(guard);
    trace(result.message,0);
    if(result.applied){
        menu.windowed=menu.savedWindowed=windowed;
        menu.fake=menu.savedFake;
        ++liveGeneration;
    }
    if(menu.active){
        menu.refreshDirtyMessage();
        if(menu.message.empty()||!result.applied)menu.message=result.message;
    }
}
// Use the renderer-owned frame surface only during its lifetime. Never
// retain DirectDraw pointers across a device reset.
struct FittedFrame {
    LONG side,height,right;
    explicit FittedFrame(unsigned char* base):
        side(live::field<int>(base,0x39ed)),height(live::field<int>(base,0x3a05)),
        right(side+live::field<int>(base,0x39fd)){}
    HRESULT panels(IDirectDrawSurface7* target,IDirectDrawSurface7* art)const{
        RECT src[]={{0,0,189,600},{611,0,800,600}};
        RECT dst[]={{0,0,side,height},{right,0,right+side,height}};
        for(int i=0;i<2;i++){
            HRESULT hr=target->Blt(&dst[i],art,&src[i],DDBLT_WAIT,nullptr);
            if(FAILED(hr))return hr;
        }
        return DD_OK;
    }
    HRESULT preview(IDirectDrawSurface7* target,IDirectDrawSurface7* source)const{
        RECT sample{0,0,150,196};
        RECT slot{right+MulDiv(18,side,189),MulDiv(314,height,600),
                  right+MulDiv(168,side,189),MulDiv(510,height,600)};
        return target->Blt(&slot,source,&sample,DDBLT_WAIT,nullptr);
    }
    HRESULT loadingFrame(IDirectDrawSurface7* target,IDirectDrawSurface7* source)const{
        // The central artwork is a 422 x 563 crop, independent of the
        // gameplay viewport. Preserve its proportions between the panels.
        RECT opening{189,18,611,581};
        const LONG width=right-side;
        const LONG w=std::min<LONG>(width,MulDiv(height,422,563));
        const LONG h=std::min<LONG>(height,MulDiv(width,563,422));
        const LONG x=side+(width-w)/2,y=(height-h)/2;
        RECT middle{side,0,right,height},dest{x,y,x+w,y+h};
        DDBLTFX black{};
        black.dwSize=sizeof(black);
        HRESULT hr=target->Blt(&middle,nullptr,nullptr,DDBLT_WAIT|DDBLT_COLORFILL,&black);
        if(FAILED(hr))return hr;
        hr=target->Blt(&dest,source,&opening,DDBLT_WAIT,nullptr);
        return FAILED(hr)?hr:panels(target,source);
    }
};
static void drawBorders(IDirectDrawSurface7* target){
    if(live::activeLayout()!=2)return;
    auto base=live::image();
    auto app=live::field<unsigned char*>(base,0x163da4);
    if(!app)return;
    // The unpaused frame callback passes null. Resolve the current back buffer
    // each time because device resets and scene changes can replace it.
    if(!target)target=live::field<IDirectDrawSurface7*>(app,0xa4);
    auto art=live::field<IDirectDrawSurface7*>(app,0x250);
    FittedFrame frame(base);
    if(!target||!art||art==target||FAILED(frame.panels(target,art)))return;
    // The first row of the 3D view gets partial coverage at the top edge.
    // Extend the adjacent rendered row without changing either side panel.
    RECT first{frame.side,0,frame.right,1},second{frame.side,1,frame.right,2};
    target->Blt(&first,target,&second,DDBLT_WAIT,nullptr);
    auto selected=reinterpret_cast<int(__thiscall*)(void*)>(base+0x79f0);
    unsigned lane=selected(app+0x20);
    if(lane>=7)return;
    auto preview=live::field<IDirectDrawSurface7*>(app,0x254+4*lane);
    if(preview)frame.preview(target,preview);
}
#include "speed_meter.h"
// Only the simulation thread touches the ball input.
static atomic<int> sensitivity{0};
static void updateSensitivity(void* game){
    int& level=live::field<int>(static_cast<unsigned char*>(game),0xfd4);
    int choice=sensitivity.load();
    if(!choice){
        int saved=GetPrivateProfileIntW(L"Input",L"MouseSensitivity",4,
                                       (gameDirectory()/L"HyperBowl.ini").c_str());
        choice=(saved>=1&&saved<=10)?saved:4;
        sensitivity.store(choice);
    }
    // The input table in link_settings.py indexes the Normal dot (4) at 5.
    level=choice+1;

}

extern "C" int __stdcall PauseSettings(IDirectDrawSurface7* surface,int key,int paused){
 if(key==-112){updateSensitivity(surface);return 0;}
 if(key==-110)return startupDisplay();
 if(key==-108)return textureClamp::create(*reinterpret_cast<const textureClamp::CreateArgs*>(surface));
 if(key==-109){
    textureClamp::apply(reinterpret_cast<const unsigned char*>(surface),reinterpret_cast<IDirect3DDevice7*>(paused),trace);
    return 0;
 }
 if(key<=-10000){
    const UINT message=-10000-key;
    const auto data=reinterpret_cast<LPARAM>(surface);
    if(displayShortcuts&&message==windowMode::toggleFullscreen){
        toggleWindowMode();
        return 1;
    }
    if(displayShortcuts&&message==windowMode::restoreFullscreen){

        const HWND hwnd=windowMode::gameWindow();
        if(windowMode::fullscreenSuspended&&hwnd&&!IsIconic(hwnd)&&GetForegroundWindow()==hwnd){
            windowMode::fullscreenSuspended=false;
            if(windowMode::minimizeFullscreen){
                MONITORINFO monitor{sizeof(monitor)};
                RECT bounds{};
                if(GetMonitorInfoW(MonitorFromWindow(hwnd,MONITOR_DEFAULTTONEAREST),&monitor)&&
                   GetWindowRect(hwnd,&bounds)&&!EqualRect(&bounds,&monitor.rcMonitor)){
                    const bool restored=live::reloadGraphics();
                    trace("Restored fullscreen after focus return",restored);
                }
            }
        }
        return 1;
    }
    return windowMode::message(message,static_cast<WPARAM>(paused),data);
 }
 if(key==-106||key==-107){
    if(key==-106){
        static bool firstLoading=true;
        if(firstLoading){
            firstLoading=false;
            const bool windowed=savedWindowMode();
            displayShortcuts=true;
            quality::Config startup;
            windowMode::borderless=!windowed&&startup.load(gameDirectory()/"dgVoodoo.conf")&&startup.fake;
            windowMode::minimizeFullscreen=!windowed&&!windowMode::borderless;
            const DWORD thread=GetWindowThreadProcessId(windowMode::gameWindow(),nullptr);
            if(thread){
                SetWindowsHookExW(WH_GETMESSAGE,displayKeys,nullptr,thread);
                SetWindowsHookExW(WH_CBT,windowActivation,nullptr,thread);
            }
            if(windowed||windowMode::borderless)windowMode::attach();
        }
    }
    auto source=reinterpret_cast<IDirectDrawSurface7*>(paused);
    if(surface&&source&&live::activeLayout()==2){
        FittedFrame frame(live::image());
        return key==-107?frame.preview(surface,source):frame.loadingFrame(surface,source);
    }
    return loading::draw(surface,source,key==-107);
 }
 if(key==-111)return live::projectHud(surface,reinterpret_cast<float*>(paused));
 if(key>=-104&&key<=-100){
    live::hudEvent(surface,key);
    return 0;
 }
 // A zero-key callback comes from the frame renderer. Window messages
 // additionally release confinement immediately on focus loss or minimize.
 if(key==0){
    windowMode::updateCursor(paused!=0);
    drawBorders(surface);
    if(!paused)speedMeter::draw(sensitivity.load());
 }
 unique_lock<recursive_mutex> lock(guard);
 if(!paused&&!surface&&(key==VK_LEFT||key==VK_RIGHT)){
    int level=sensitivity.load();
    if(level){
        int next=clamp(level+(key==VK_RIGHT?1:-1),1,10);
        speedMeter::shownAt.store(GetTickCount());
        if(next!=level){
            sensitivity.store(next);
            WritePrivateProfileStringW(L"Input",L"MouseSensitivity",to_wstring(next).c_str(),
                                       (gameDirectory()/L"HyperBowl.ini").c_str());
        }
        return 1;
    }
 }
 if(!paused){menu.width=0;menu.pressed=-1;menu.active=false;menu.settingsSelected=false;return 0;}
 if(!surface){
    if(key==VK_RETURN&&menu.active&&!menu.qualityPage&&!menu.openPrompt()){

        live::Choice target{};
        target.frame=menu.frame;
        const char* size=menu.modes[menu.index].size.c_str();
        if(sscanf_s(size,"%ux%u",&target.width,&target.height)!=2)return 1;
        const bool windowed=menu.windowed;
        const bool changeWindow=menu.windowAvailable&&(windowed!=menu.savedWindowed||menu.fake!=menu.savedFake);
        const bool changeOutput=menu.outputIndex!=menu.savedOutput;
        const auto output=changeOutput?menu.outputs[menu.outputIndex]:displayOutputs::Output{};
        trace("Switch requested height",target.height);
        lock.unlock();
        const auto result=applyDisplay(target,changeWindow,windowed,changeOutput?&output:nullptr,changeWindow?int(menu.fake):-1);
        lock.lock();
        trace(result.message,0);
        menu.message=result.message;
        if(result.applied){
            ++liveGeneration;
        }
        if(result.applied||result.outputSaved||strcmp(result.message,"Resolution already active")==0){
            if(result.windowChanged){menu.savedWindowed=windowed;menu.savedFake=menu.fake;}
            if(result.outputSaved)menu.savedOutput=menu.outputIndex;
            // Switching monitors alone must not persist a temporary fallback.
            if(menu.value()!=menu.stored)menu.save();
        }
        return 1;
    }
    const int handled=menu.key(key,paused);
    if(menu.qualitySaved){
        menu.qualitySaved=false;
        lock.unlock();
        const bool windowed=savedWindowMode();
        windowMode::holdAcrossReset(windowed,windowMode::borderless);
        const bool applied=live::reloadGraphics();
        if(windowed||windowMode::borderless)windowMode::attach();
        lock.lock();
        if(applied){
            ++liveGeneration;
            menu.message="Graphics settings applied";
            trace("Graphics quality applied live",1);
        }else trace("Graphics quality saved for next launch",0);
    }
    return handled;
 }
 static bool first=true;
 if(first){trace("Pause draw state",paused);first=false;}
 DDSURFACEDESC2 desc={};desc.dwSize=sizeof(desc);
 HDC dc=nullptr;
 HRESULT hr=surface->GetSurfaceDesc(&desc);
 if(SUCCEEDED(hr))hr=surface->GetDC(&dc);
 if(FAILED(hr)){
    static HRESULT last=S_OK;
    if(last!=hr){trace("Pause surface error",hr);last=hr;}
    menu.active=false;return 0;
 }
 if(paused>=1 && paused<=5)menu.paint(dc,desc.dwWidth,desc.dwHeight,paused);
#ifdef HYPERBOWL_DIAGNOSTICS
 if(menu.active){
    static DWORD lastWidth=0,lastHeight=0;
    static unsigned lastGeneration=0;
    if(lastWidth!=desc.dwWidth||lastHeight!=desc.dwHeight||lastGeneration!=liveGeneration){
        lastGeneration=liveGeneration;
        ofstream out(gameDirectory()/"PauseSettings.log",ios::app);
        out<<"Pause rendered at "<<desc.dwWidth<<"x"<<desc.dwHeight<<"\n";
        auto base=live::image();
        auto* app=live::field<unsigned char*>(base,0x163da4);
        auto* device=app?live::field<IDirect3DDevice7*>(app,0xa0):nullptr;
        D3DVIEWPORT7 viewport{};
        if(device&&SUCCEEDED(device->GetViewport(&viewport))){
            out<<"Game viewport "<<viewport.dwWidth<<"x"<<viewport.dwHeight
               <<" at "<<viewport.dwX<<","<<viewport.dwY<<"\n";
        }
        lastWidth=desc.dwWidth;
        lastHeight=desc.dwHeight;
    }
 }
#endif
 surface->ReleaseDC(dc);
 return paused>=1 && paused<=5;
}


















