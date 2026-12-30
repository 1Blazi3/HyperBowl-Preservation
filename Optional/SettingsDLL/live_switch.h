#include <cstring>
#include <cstdint>
#include "LiveRanges.h"
#include <fstream>
#include <vector>
#include <string>
#include <cmath>
#include <mutex>
#include <atomic>
#include <functional>

namespace live {
    constexpr unsigned descriptor=0x418, modes=0x4bc, count=0x4c0, modeIndex=0x4c4;
    template<class T> T& field(void* obj,unsigned offset){
        return *reinterpret_cast<T*>(static_cast<unsigned char*>(obj)+offset);
    }
    unsigned char* image(){return reinterpret_cast<unsigned char*>(GetModuleHandleW(nullptr));}
    inline std::atomic<bool> limitHudWidth{false};
    static void* hudNodes[4]{};
    static std::recursive_mutex hudLock;
    void hudEvent(void* node,int event){
        std::lock_guard<std::recursive_mutex> hold(hudLock);
        if(event==-104){
            for(auto& entry:hudNodes)if(entry==node)entry=nullptr;
        }else if(event>=-103&&event<=-100){
            hudNodes[-100-event]=node;
        }
    }
    unsigned activeLayout();
#include "hud_projection.h"
#include "player_banner.h"
    bool playerBanner(void* mesh,bool inset,float* matrix){
        auto g=field<void*>(mesh,0x58);
        return g && drawPlayerBanner(field<unsigned>(g,0x1c),field<unsigned char>(g,0x25)!=0,
                                     field<float*>(g,0x28),inset,matrix);
    }
    bool projectHud(void* mesh,float* matrix){
        int side=0;
        {
            std::lock_guard<std::recursive_mutex> hold(hudLock);
            void* node=mesh;
            for(int depth=0;node&&depth<64&&!side;++depth){
                for(int i=0;i<4;++i)
                    if(hudNodes[i]==node){side=i==3?-1:1;break;}
                if(!side)node=field<void*>(node,8);
            }
        }
        if(!side)return false;
        const bool framed=activeLayout()==1;
        const auto width=field<uint16_t>(image(),0x3f711);
        const auto height=field<uint16_t>(image(),0x3f70c);
        const bool inset=!framed&&height&&width*9>height*16&&limitHudWidth.load(std::memory_order_relaxed);
        if(side<0&&playerBanner(mesh,inset,matrix))return true;
        if(framed)return false;
        auto b=image();
        const float nearPlane=-field<float>(b,0x144504);
        if(!(nearPlane>0))return false;
        float tanX=field<float>(b,0x144510)/nearPlane;
        if(inset)tanX*=float(height*16)/float(width*9);
        shiftHud(matrix,&field<float>(b,0x12f3b0),side,tanX,field<float>(b,0x14450c)/nearPlane);
        return false;
    }
    using Bytes=std::vector<unsigned char>;
    struct Choice { unsigned width,height; unsigned frame; };
    // 0 full, 1 classic, 2 full-height side panels.
#include "profile_math.h"
    unsigned activeLayout(){
        auto b=image();
        if(!field<unsigned>(b,0x39ed))return 0;
        if(field<unsigned>(b,0x39f5))return 1;
        return 2;
    }
    void inset(Bytes& bytes,Choice mode){
        if(mode.frame<2)return;
        auto put=[&](unsigned address,auto value){
            size_t pos=0;
            for(auto r:liveRanges){
                if(address>=r.start&&address+sizeof(value)<=r.end){
                    std::memcpy(bytes.data()+pos+address-r.start,&value,sizeof(value));
                    return;
                }
                pos+=r.end-r.start;
            }
        };
        const uint16_t left=MulDiv(mode.height,189,600);
        const uint16_t width=mode.width-2*left;
        for(auto p:{0x39ed,0x3ffd1,0x3fa2c,0x3fad8})put(p,left);
        for(auto p:{0x39fd,0x3ffe1,0x3f711})put(p,width);
        const double ratio=double(width)/mode.height,pi=std::acos(-1.);
        // Fitted borders can leave less than the original playfield width.
        const double aspect=std::max(ratio,422./563);
        const double slope=std::tan(26.25*pi/180)*563/422;
        put(0x3f746,float(360/pi*std::atan(slope*aspect)));
        put(0x3f74b,float(360/pi*std::atan(std::tan(35*pi/180)*aspect/ratio)));
    }
    inline Choice currentChoice(void* renderer){
        auto* active=static_cast<unsigned char*>(renderer)+descriptor;
        return {field<const unsigned>(active,12),field<const unsigned>(active,8),
                activeLayout()};
    }
    bool modeFor(void* renderer,unsigned w,unsigned h,unsigned& index){
        auto* list=field<unsigned char*>(renderer,modes);
        const auto entries=field<unsigned>(renderer,count);
        if(!list||entries>4096)return false;
        for(index=0;index<entries;++index){
            auto* entry=list+0x7c*index;
            if(field<unsigned>(entry,12)==w && field<unsigned>(entry,8)==h &&
               field<unsigned>(entry,0x54)==16)return true;
        }
        return false;
    }
    bool supported(unsigned w,unsigned h){
        auto* app=field<unsigned char*>(image(),0x163da4);
        auto* renderer=app?field<unsigned char*>(app,0x94):nullptr;
        unsigned index;
        return renderer&&modeFor(renderer,w,h,index);
    }
#include "profile_seeds.h"
    bool makeProfile(Choice mode,Bytes& result){
        const auto match=reference(mode);
        for(const auto& seed:seeds){
            if(seed.mode.width!=match.width||seed.mode.height!=match.height||seed.mode.frame!=match.frame)continue;
            result.assign(seed.values,seed.values+profileSize);
            resizeProfile(result,mode);
            inset(result,mode);
            return true;
        }
        return false;
    }
    bool selectProfiles(Choice from,Choice to,Bytes& previous,Bytes& next){
        return makeProfile(from,previous)&&makeProfile(to,next);
    }
    bool applyProfile(const Bytes& from,const Bytes& to){
        auto base=image();
        size_t i=0;
        for(auto range:liveRanges)
            for(unsigned offset=range.start;offset<range.end;++offset)
                if(base[offset]!=from[i++])return false;
        DWORD textProtect, dataProtect, ignored;
        if(!VirtualProtect(base+0x1000,0xa8000,PAGE_EXECUTE_READWRITE,&textProtect))return false;
        if(!VirtualProtect(base+0xa9000,0x1000,PAGE_READWRITE,&dataProtect)){
            VirtualProtect(base+0x1000,0xa8000,textProtect,&ignored);
            return false;
        }
        i=0;
        for(auto range:liveRanges){
            auto length=range.end-range.start;
            std::memcpy(base+range.start,to.data()+i,length);
            i+=length;
        }
        // pause_link duplicates the two pause-menu anchors after profile
        // generation. Keep these copies in sync on startup, switch and rollback.
        std::memcpy(base+0xa8c84,base+0x3b87,4);
        std::memcpy(base+0xa8cc4,base+0x3bed,4);
        FlushInstructionCache(GetCurrentProcess(),base+0x1000,0xa8000);
        VirtualProtect(base+0xa9000,0x1000,dataProtect,&ignored);
        VirtualProtect(base+0x1000,0xa8000,textProtect,&ignored);
        return true;
    }
    bool reloadGraphics(){
        auto* base=image();
        if(reinterpret_cast<uintptr_t>(base)!=0x400000)return false;
        auto* app=field<unsigned char*>(base,0x163da4);
        if(!app||!field<int>(app,0xc))return false;
        auto* renderer=field<unsigned char*>(app,0x94);
        if(!renderer||field<int>(renderer,0x494)!=0)return false;
        const auto width=field<unsigned>(renderer,descriptor+12),height=field<unsigned>(renderer,descriptor+8);
        auto reset=reinterpret_cast<int(__thiscall*)(void*)>(base+0x67400);
        field<int>(app,0xc)=0;
        const int result=reset(app);
        if(result<0)return false;
        field<int>(app,0xc)=1;
        auto* surface=field<IDirectDrawSurface7*>(app,0xa4);
        DDSURFACEDESC2 actual{};
        actual.dwSize=sizeof(actual);
        return surface&&SUCCEEDED(surface->GetSurfaceDesc(&actual))&&
               actual.dwWidth==width&&actual.dwHeight==height;
    }

    const char* apply(Choice target,
                      bool forceReset=false,const std::function<bool()>& rollbackWindow={}){
        auto base=image();
        if(reinterpret_cast<uintptr_t>(base)!=0x400000)return "Unexpected game image";
        auto* app=field<unsigned char*>(base,0x163da4);
        if(!app || !field<int>(app,0xc))return "Graphics are not ready";
        auto* renderer=field<unsigned char*>(app,0x94);
        if(!renderer || field<int>(renderer,0x494)!=0)return "Fullscreen mode required";
        const unsigned width=target.width,height=target.height;
        auto* active=renderer+descriptor;
        const Choice from=currentChoice(renderer);
        if(!forceReset&&from.width==width&&from.height==height&&from.frame==target.frame)
            return "Resolution already active";
        unsigned choice;
        if(!modeFor(renderer,width,height,choice))return "The renderer does not list this mode";
        Bytes previousProfile,nextProfile;
        if(!selectProfiles(from,target,previousProfile,nextProfile))
            return "Could not find the display profile";
        auto* list=field<unsigned char*>(renderer,modes);
        unsigned char previous[0x7c];
        std::memcpy(previous,active,sizeof(previous));
        unsigned previousIndex=field<unsigned>(renderer,modeIndex);

        if(!applyProfile(previousProfile,nextProfile))return "Could not load the display profile";
        std::memcpy(active,list+0x7c*choice,sizeof(previous));
        field<unsigned>(renderer,modeIndex)=choice;
        auto reset=reinterpret_cast<int(__thiscall*)(void*)>(base+0x67400);
        auto projection=reinterpret_cast<void(__cdecl*)(float,float,float,float,int,int)>(base+0x3f960);
        auto refresh=[&]{
            projection(field<float>(base,0x3f74b),field<float>(base,0x3f746),-0.5f,-7500.0f,
                       field<int>(base,0x3f711),field<int>(base,0x3f70c));
        };
        field<int>(app,0xc)=0;
        int result=reset(app);
        auto actualMode=[&]{
            auto* surface=field<IDirectDrawSurface7*>(app,0xa4);
            DDSURFACEDESC2 actual{};
            actual.dwSize=sizeof(actual);
            return surface && SUCCEEDED(surface->GetSurfaceDesc(&actual)) &&
                   actual.dwWidth==width && actual.dwHeight==height;
        };
        if(result<0 || !actualMode()){
            if(rollbackWindow&&!rollbackWindow())return "Unable to restore the previous window settings";
            if(!applyProfile(nextProfile,previousProfile))return "Unable to restore the previous display profile";
            std::memcpy(active,previous,sizeof(previous));
            field<unsigned>(renderer,modeIndex)=previousIndex;
            result=reset(app);
            if(result<0)return "The previous mode could not be restored";
            refresh();
            field<int>(app,0xc)=1;
            return "Mode failed. Previous resolution restored";
        }
        refresh();

        field<int>(app,0xc)=1;
        return "Resolution applied";
    }
}
