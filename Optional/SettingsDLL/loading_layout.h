#pragma once
#include <ddraw.h>

namespace loading {
    // The preview sits inside the right-hand cutout of the stock 800x600 art.
    inline RECT artRect(DWORD width,DWORD height){
        const LONG artWidth=std::min<LONG>(width,MulDiv(height,800,600));
        const LONG artHeight=MulDiv(artWidth,600,800);
        const LONG left=(static_cast<LONG>(width)-artWidth)/2;
        const LONG top=(static_cast<LONG>(height)-artHeight)/2;
        return {left,top,left+artWidth,top+artHeight};
    }
    inline RECT previewRect(const RECT& art){
        const LONG width=art.right-art.left,height=art.bottom-art.top;
        return {art.left+MulDiv(629,width,800),art.top+MulDiv(314,height,600),
                art.left+MulDiv(779,width,800),art.top+MulDiv(510,height,600)};
    }
    inline HRESULT draw(IDirectDrawSurface7* target,IDirectDrawSurface7* source,bool preview){
        if(!target||!source)return DDERR_INVALIDPARAMS;
        DDSURFACEDESC2 surface={};
        surface.dwSize=sizeof(surface);
        const HRESULT hr=target->GetSurfaceDesc(&surface);
        if(FAILED(hr))return hr;
        const RECT art=artRect(surface.dwWidth,surface.dwHeight);
        if(preview){
            RECT dest=previewRect(art);
            RECT src={0,0,150,196};
            return target->Blt(&dest,source,&src,DDBLT_WAIT,nullptr);
        }
        const LONG width=static_cast<LONG>(surface.dwWidth),height=static_cast<LONG>(surface.dwHeight);
        RECT outside[]={{0,0,art.left,height},{art.right,0,width,height},
                        {art.left,0,art.right,art.top},{art.left,art.bottom,art.right,height}};
        DDBLTFX clear={};
        clear.dwSize=sizeof(clear);
        for(auto& area:outside){
            if(area.left>=area.right||area.top>=area.bottom)continue;
            const HRESULT fill=target->Blt(&area,nullptr,nullptr,DDBLT_WAIT|DDBLT_COLORFILL,&clear);
            if(FAILED(fill))return fill;
        }
        RECT dest=art;
        return target->Blt(&dest,source,nullptr,DDBLT_WAIT,nullptr);
    }
}
