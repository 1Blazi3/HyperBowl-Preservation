#pragma once
#include <algorithm>
#include <array>
#include <cctype>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <string>

namespace quality {
    struct Option { const char* value; const char* label; };
    constexpr std::array<Option,4> aa{{
        {"off","Off"},{"2x","2x"},{"4x","4x"},{"8x","8x"}
    }};
    constexpr std::array<Option,5> af{{
        {"1","1x (off)"},{"2","2x"},{"4","4x"},{"8","8x"},{"16","16x"}
    }};

    inline std::string lowercase(std::string text){
        for(auto& c:text)c=static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
        return text;
    }

    struct Span { size_t start=0,length=0; bool found=false; };
    struct Config {
        std::string text;
        Span aaValue,afValue,fullscreenValue,appControlledValue,captureValue,freeMouseValue;
        Span attr;
        bool fake=false;
        Span adapterValue,outputValue;
        bool load(const std::filesystem::path& path){
            std::ifstream in(path,std::ios::binary);
            if(!in)return false;
            text.assign(std::istreambuf_iterator<char>(in),std::istreambuf_iterator<char>());
            std::string section;
            aaValue={};
            afValue={};
            fullscreenValue={};
            appControlledValue={};
            captureValue={};
            freeMouseValue={};
            attr={}; fake=false;
            adapterValue={};
            outputValue={};
            for(size_t line=0;line<text.size();){
                const auto end=text.find('\n',line);
                const auto stop=end==std::string::npos?text.size():end;
                const auto first=text.find_first_not_of(" \t\r",line);
                if(first<stop && text[first]=='['){
                    const auto close=text.find(']',first);
                    section=close<stop?lowercase(text.substr(first,close-first+1)):"";
                }else if(first<stop && text[first]!=';'){
                    const auto equal=text.find('=',first);
                    if(equal<stop){
                        const auto keyEnd=text.find_last_not_of(" \t",equal-1);
                        const auto key=lowercase(text.substr(first,keyEnd-first+1));
                        Span* value=nullptr;
                        if(section=="[directx]"){
                            if(key=="antialiasing")value=&aaValue;
                            if(key=="filtering")value=&afValue;
                            if(key=="appcontrolledscreenmode")value=&appControlledValue;
                        }else if(section=="[general]"){
                            if(key=="fullscreenmode")value=&fullscreenValue;
                            if(key=="capturemouse")value=&captureValue;
                            if(key=="adapters")value=&adapterValue;
                            if(key=="fullscreenoutput")value=&outputValue;
                        }else if(section=="[generalext]"&&key=="freemouse")value=&freeMouseValue;
                        if(section=="[generalext]"&&key=="fullscreenattributes"){
                            const auto limit=std::min(stop,text.find_first_of(";\r",equal+1));
                            const auto pos=std::min(limit,text.find_first_not_of(" \t",equal+1));
                            const auto len=pos==limit?0:text.find_last_not_of(" \t",limit-1)+1-pos;
                            attr={pos,len,true};
                            fake=lowercase(text.substr(pos,len))=="fake";
                        }
                        if(value){
                            const auto start=text.find_first_not_of(" \t\r",equal+1);
                            const auto finish=text.find_first_of(" \t\r;\n",start);
                            if(value->found || start>=stop || text[start]==';')return false;
                            *value={start,std::min(finish,stop)-start,true};
                        }
                    }
                }
                line=stop==text.size()?stop:stop+1;
            }
            return aaValue.found&&afValue.found;
        }
        bool save(const std::filesystem::path& path,int antialias,int anisotropic){
            if(!load(path))return false;
            auto change=[&](Span span,const char* value){text.replace(span.start,span.length,value);};
            if(aaValue.start>afValue.start){
                if(antialias>=0)change(aaValue,aa[antialias].value);
                if(anisotropic>=0)change(afValue,af[anisotropic].value);
            }else{
                if(anisotropic>=0)change(afValue,af[anisotropic].value);
                if(antialias>=0)change(aaValue,aa[antialias].value);
            }
            return write(path);
        }
        bool hasWindowMode()const{return fullscreenValue.found&&appControlledValue.found;}
        bool isWindowed()const{
            return hasWindowMode()&&lowercase(text.substr(fullscreenValue.start,fullscreenValue.length))=="false"&&
                   lowercase(text.substr(appControlledValue.start,appControlledValue.length))=="false";
        }
        bool hasOutput()const{return adapterValue.found&&outputValue.found;}
        bool saveDisplay(const std::filesystem::path& path,bool changeWindow,bool windowed,
                         const char* adapter,const char* output,int borderless=-1){
            if(!load(path)||(changeWindow&&!hasWindowMode())||(output&&!hasOutput()))return false;
            const bool freePointer=windowed||(borderless<0?fake:borderless!=0);
            const auto value=windowed?"false":"true";
            struct Change { Span span; const char* value; };
            if(borderless>=0&&!attr.found)return false;
            Change changes[]={{attr,borderless<0?nullptr:(borderless?"fake":"")},{fullscreenValue,changeWindow?value:nullptr},
                              {appControlledValue,changeWindow?value:nullptr},
                              {captureValue,changeWindow?(freePointer?"false":"true"):nullptr},
                              {freeMouseValue,changeWindow?(freePointer?"true":"false"):nullptr},
                              {adapterValue,adapter},{outputValue,output}};
            std::sort(std::begin(changes),std::end(changes),[](const Change& a,const Change& b){
                return a.span.start>b.span.start;
            });
            for(const auto& change:changes)
                if(change.span.found&&change.value)text.replace(change.span.start,change.span.length,change.value);
            return write(path);
        }
        bool write(const std::filesystem::path& path){
            auto pending=path;
            pending+=L".menu.tmp";
            std::ofstream out(pending,std::ios::binary|std::ios::trunc);
            out.write(text.data(),text.size());
            out.close();
            return out&&MoveFileExW(pending.c_str(),path.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH);
        }
    };

    template<size_t N> int selected(const std::array<Option,N>& options,const std::string& value,int fallback){
        const auto token=lowercase(value);
        for(size_t i=0;i<N;++i)if(token==options[i].value)return static_cast<int>(i);
        return fallback;
    }
}
