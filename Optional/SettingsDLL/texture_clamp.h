#pragma once
#include <cstdint>
#include <charconv>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <vector>
#include <unordered_map>

// Sampler overrides for the original artwork with visible seams.
// Enabled by the settings linker during the executable patch.
namespace textureClamp {
    enum Axis { None, U, V, UV };
    struct Artwork {
        unsigned width,height;
        uint32_t fingerprint;
        Axis axis;
        std::string label;
        mutable bool logged=false;
    };
    static std::vector<Artwork> artwork;

    // Called once before texture creation. Registered surfaces keep pointers
    // into this table for the rest of the process, including display resets.
    void load(const std::filesystem::path& path){
        std::ifstream ini(path);
        std::string line;
        bool active=false;
        while(std::getline(ini,line)){
            auto first=line.find_first_not_of(" \t");
            if(first==std::string::npos||line[first]==';'||line[first]=='#')continue;
            if(line[first]=='['){
                active=line.compare(first,15,"[TextureClamps]")==0;
                continue;
            }
            auto eq=line.find('=');
            if(!active||eq==std::string::npos||eq==first)continue;
            std::istringstream fields(line.substr(eq+1));
            unsigned width,height;
            char separator;
            std::string hash,axis,extra;
            if(!(fields>>width>>separator>>height>>hash>>axis)||
               (separator!='x'&&separator!='X')||!width||!height||
               width>4096||height>4096||hash.size()!=8||
               (fields>>extra && extra[0]!=';'))continue;
            uint32_t fingerprint;
            auto end=hash.data()+hash.size();
            auto parsed=std::from_chars(hash.data(),end,fingerprint,16);
            if(parsed.ec!=std::errc{}||parsed.ptr!=end)continue;
            Axis clamp=axis=="U"?U:axis=="V"?V:axis=="UV"?UV:None;
            if(clamp==None)continue;
            auto last=line.find_last_not_of(" \t",eq-1);
            artwork.push_back({width,height,fingerprint,clamp,line.substr(first,last-first+1)});
        }
    }

    struct CreateArgs {
        const uint8_t* pixels;
        unsigned width,height;
        int format;
        IDirectDrawSurface7** surface;
        int levels,sourceHasLevels;
    };
    using Log=void(*)(const char*,int);
    struct Sampler {
        IDirect3DDevice7* device=nullptr;
        DWORD originalMode=0;
        Axis axis=None;
        bool valid=false;

        bool apply(IDirect3DDevice7* next,DWORD mode,Axis clamp){
            if(valid&&next==device&&mode==originalMode&&clamp==axis)return true;
            valid=false;
            // Write both axes explicitly. The wrapper caches ADDRESS
            // separately, so an unchanged combined value can leave an
            // earlier single-axis override active.
            const DWORD u=(clamp&U)?D3DTADDRESS_CLAMP:mode;
            const DWORD v=(clamp&V)?D3DTADDRESS_CLAMP:mode;
            if(FAILED(next->SetTextureStageState(0,D3DTSS_ADDRESSU,u))||
               FAILED(next->SetTextureStageState(0,D3DTSS_ADDRESSV,v)))return false;
            device=next;
            originalMode=mode;
            axis=clamp;
            valid=true;
            return true;
        }
    };

    static std::mutex lock;
    static std::unordered_map<IDirectDrawSurface7*,const Artwork*> registered;
    static Sampler sampler;


    const Artwork* identify(const CreateArgs& args){
        if(!args.pixels)return nullptr;
        auto sameSize=[&](const Artwork& entry){
            return entry.width==args.width&&entry.height==args.height;
        };
        if(std::none_of(artwork.begin(),artwork.end(),sameSize))return nullptr;
        uint32_t fingerprint=2166136261u;
        for(unsigned i=0;i<args.width*args.height*4;++i)fingerprint=(fingerprint^args.pixels[i])*16777619u;
        for(const auto& entry:artwork)
            if(sameSize(entry)&&entry.fingerprint==fingerprint)return &entry;
        return nullptr;
    }

    int create(const CreateArgs& args){
        // The native call pushes the texture format before the output slot
        // in argument order. Only the fifth stack word is a surface pointer.
        using Create=unsigned char(__cdecl*)(const uint8_t*,unsigned,unsigned,int,IDirectDrawSurface7**,int,int);
        const auto original=reinterpret_cast<Create>(live::image()+0x3df50);
        const auto* match=identify(args);
        const auto result=original(args.pixels,args.width,args.height,args.format,args.surface,args.levels,args.sourceHasLevels);
        if(result&&args.surface&&*args.surface){
            std::lock_guard<std::mutex> hold(lock);
            // Later textures can reuse addresses. Refresh registrations at
            // every engine creation site, including device-reset reloads.
            if(match)registered[*args.surface]=match;
            else registered.erase(*args.surface);
            sampler.valid=false;
        }
        return result;
    }

    void apply(const unsigned char* batch,IDirect3DDevice7* device,Log log){
        auto* surface=*reinterpret_cast<IDirectDrawSurface7* const*>(batch);
        DWORD requested=batch[5];
        std::lock_guard<std::mutex> hold(lock);
        const auto found=registered.find(surface);
        const auto* match=requested==D3DTADDRESS_WRAP&&found!=registered.end()?found->second:nullptr;
        auto& engineMode=live::field<DWORD>(live::image(),0xc7fac);
        if(engineMode!=requested)sampler.valid=false;
        if(sampler.apply(device,requested,match?match->axis:None)){
            engineMode=requested;
            if(match&&!match->logged){
                log(match->label.c_str(),match->axis);
                match->logged=true;
            }
        }
    }
}
