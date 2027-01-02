#pragma once
#include <dxgi.h>
#include <wrl/client.h>
#include <string>
#include <vector>

namespace displayOutputs {
    struct Output { std::string label,adapter,output; HMONITOR monitor=nullptr; };

    inline std::vector<Output> enumerate(){
        using Microsoft::WRL::ComPtr;
        std::vector<Output> displays={{"Default","all","default"}};
        ComPtr<IDXGIFactory1> factory;
        if(FAILED(CreateDXGIFactory1(IID_PPV_ARGS(&factory))))return displays;
        for(UINT a=0;;++a){
            ComPtr<IDXGIAdapter1> adapter;
            if(FAILED(factory->EnumAdapters1(a,&adapter)))break;
            for(UINT o=0;;++o){
                ComPtr<IDXGIOutput> output;
                if(FAILED(adapter->EnumOutputs(o,&output)))break;
                DXGI_OUTPUT_DESC info{};
                if(FAILED(output->GetDesc(&info))||!info.AttachedToDesktop)continue;
                std::wstring device=info.DeviceName;
                const auto number=device.find_last_not_of(L"0123456789");
                const auto suffix=device.substr(number+1);
                const auto label=std::to_string(suffix.empty()?displays.size():std::stoul(suffix));
                displays.push_back({"Display "+label,std::to_string(a+1),std::to_string(o+1),info.Monitor});
            }
        }
        return displays;
    }
}
