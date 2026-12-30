#pragma once
#include <cstdint>
#include <unordered_map>

// Sampler overrides for the original artwork with visible seams.
// The linker enables these callbacks in builds with TextureClamp.flag.
namespace textureClamp {
    enum Axis { None, U, V };
    struct Artwork { unsigned width; uint32_t fingerprint; Axis axis; const char* label; };
    // Base-level RGBA fingerprints from the known GutterEdge textures. All
    // are 128 texels high. Include every frame of the original Rome fire.
    constexpr Artwork artwork[]={
        {64,0xa1ac8ce0,U,"SF street light"},
        {128,0x587774ec,V,"Rome centre statue"},
        {32,0x54a126ac,V,"High Seas lighthouse"},
        {128,0xce6ec4e2,V,"Rome fire frame 1"}, {128,0x73005469,V,"Rome fire frame 2"},
        {128,0x3d653b90,V,"Rome fire frame 3"}, {128,0x88f581e8,V,"Rome fire frame 4"},
        {128,0xf7589a18,V,"Rome fire frame 5"}, {128,0xb41679b8,V,"Rome fire frame 6"},
    };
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
            const DWORD u=clamp==U?D3DTADDRESS_CLAMP:mode;
            const DWORD v=clamp==V?D3DTADDRESS_CLAMP:mode;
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
    static unsigned logged=0;

    const Artwork* identify(const CreateArgs& args){
        if(!args.pixels||args.height!=128||(args.width!=32&&args.width!=64&&args.width!=128))return nullptr;
        uint32_t fingerprint=2166136261u;
        for(unsigned i=0;i<args.width*args.height*4;++i)fingerprint=(fingerprint^args.pixels[i])*16777619u;
        for(const auto& entry:artwork)
            if(entry.width==args.width&&entry.fingerprint==fingerprint)return &entry;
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
            if(match){
                unsigned bit=1u<<(match-artwork);
                if(!(logged&bit)){log(match->label,match->axis);logged|=bit;}
            }
        }
    }
}
