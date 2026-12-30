#pragma once
#include <set>
#include <numeric>
#include <sstream>
#include <filesystem>

namespace gameConfig {
    using Size=std::pair<unsigned,unsigned>;
    inline std::string group(unsigned w,unsigned h){
        if(!w||!h||w%2||h%2||w>7680||h>4320)return {};
        if(w==800&&h==600)return "4:3";
        const double ratio=double(w)/h;
        auto custom=[&]{
            const unsigned divisor=std::gcd(w,h);
            return std::to_string(w/divisor)+":"+std::to_string(h/divisor);
        };
        if(w<h){
            if(w<720||h>3840||ratio<9./22)return {};
            if(std::abs(ratio-.75)<.012)return "3:4";
            if(std::abs(ratio-9./16)<.012)return "9:16";
            if(std::abs(ratio-9./21)<.014)return "9:21";
            return custom();
        }
        if(h<720)return {};
        if(w==h)return "1:1";
        if(w*3==h*4)return "4:3";
        if(std::abs(ratio-16./9)<.012)return "16:9";
        if(std::abs(ratio-1.6)<.008)return "16:10";
        if(std::abs(ratio-21./9)<.065)return "21:9";
        if(std::abs(ratio-32./9)<.025)return "32:9";
        return custom();
    }
    inline std::string label(unsigned w,unsigned h){
        return std::to_string(w)+"x"+std::to_string(h);
    }
    inline bool size(const std::string& text,unsigned& w,unsigned& h){
        return sscanf_s(text.c_str(),"%ux%u",&w,&h)==2&&text==label(w,h)&&!group(w,h).empty();
    }
    inline std::string read(const std::filesystem::path& path,const wchar_t* key){
        wchar_t value[4096]{};
        GetPrivateProfileStringW(L"Display",key,L"",value,4096,path.c_str());
        std::string result;
        for(auto c:value){
            if(!c)break;
            if(c!=L' '&&c!=L'\t')result+=char(towlower(c));
        }
        return result;
    }
    inline std::set<Size> choices(const std::filesystem::path& path){
        std::set<Size> result;
        auto defaults=read(path,L"DefaultModes");
        if(defaults.empty())defaults="800x600,1024x768,1152x864,1280x960,1440x1080,1600x1200,1920x1440,2048x1536,2880x2160,1280x800,1440x900,1680x1050,1920x1200,2560x1600,3456x2160,1280x720,1360x768,1366x768,1600x900,1920x1080,2560x1440,3840x2160,2560x1080,3440x1440,5120x2160,3840x1080,5120x1440,7680x2160,844x1126,1080x1440,1080x1920,1440x2560,2160x3840,1080x2560,1440x3440";
        std::istringstream settings(defaults);
        std::string token;
        unsigned w,h;
        while(std::getline(settings,token,','))if(size(token,w,h))result.emplace(w,h);
        DISPLAY_DEVICEW dev{sizeof(dev)};
        for(DWORD i=0;EnumDisplayDevicesW(nullptr,i,&dev,0);++i){
            if(!(dev.StateFlags&DISPLAY_DEVICE_ATTACHED_TO_DESKTOP))continue;
            DEVMODEW mode{};
            mode.dmSize=sizeof(mode);
            for(DWORD j=0;EnumDisplaySettingsW(dev.DeviceName,j,&mode);++j){
                w=mode.dmPelsWidth;h=mode.dmPelsHeight;
                if(mode.dmBitsPerPel>=16&&!group(w,h).empty())result.emplace(w,h);
            }
        }
        return result;
    }
    inline bool saveDisplayKeys(const std::filesystem::path& path,const wchar_t* firstKey,
                                const wchar_t* firstValue,const wchar_t* secondKey=nullptr,
                                const wchar_t* secondValue=nullptr){
        auto pending=path;
        pending+=L".tmp";
        std::error_code ec;
        if(std::filesystem::exists(path)){
            if(!std::filesystem::copy_file(path,pending,std::filesystem::copy_options::overwrite_existing,ec))return false;
        }else{
            std::ofstream file(pending);
            if(!file)return false;
            file<<"[Display]\n";
        }
        if(!WritePrivateProfileStringW(L"Display",firstKey,firstValue,pending.c_str())||
           (secondKey&&!WritePrivateProfileStringW(L"Display",secondKey,secondValue,pending.c_str())))return false;
        return MoveFileExW(pending.c_str(),path.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)!=FALSE;
    }
    inline bool save(const std::filesystem::path& path,const std::string& resolution,unsigned layout){
        const std::wstring dimensions(resolution.begin(),resolution.end());
        return saveDisplayKeys(path,L"Resolution",dimensions.c_str(),L"Layout",
                               layout==2?L"fitted":layout==1?L"original":L"full");
    }
}
