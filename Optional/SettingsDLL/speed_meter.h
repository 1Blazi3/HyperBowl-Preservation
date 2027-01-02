#pragma once

#pragma comment(lib,"gdiplus.lib")
#pragma comment(lib,"msimg32.lib")

namespace speedMeter {
static atomic<DWORD> shownAt{0};
constexpr int width=288, height=128;

// The three panels share their mattes across all nine settings.
static bool compose(int level,DWORD* pixels){
    const auto data=gameDirectory()/L"Data";
    const int masks[]={0,1,6};
    const string names[]={"meter0", level==1?"meter_middle_empty":"meter"+to_string(min(level-1,5)),
                         level<7?"meter_right_empty":"meter"+to_string(level-1)};
    int offset=0;
    for(int i=0;i<3;i++){
        Gdiplus::Bitmap panel((data/(names[i]+".bwl")).c_str());
        Gdiplus::Bitmap mask((data/("meter"+to_string(masks[i])+"-matte.bwl")).c_str());
        const int w=i?128:32;
        if(panel.GetWidth()!=w||mask.GetWidth()!=w||
           panel.GetHeight()!=height||mask.GetHeight()!=height)return false;
        Gdiplus::Rect rect(0,0,w,height);
        Gdiplus::BitmapData src{},alpha{};
        if(panel.LockBits(&rect,Gdiplus::ImageLockModeRead,PixelFormat24bppRGB,&src)!=Gdiplus::Ok)return false;
        if(mask.LockBits(&rect,Gdiplus::ImageLockModeRead,PixelFormat24bppRGB,&alpha)!=Gdiplus::Ok){
            panel.UnlockBits(&src);
            return false;
        }
        for(int y=0;y<height;y++){
            auto c=static_cast<BYTE*>(src.Scan0)+y*src.Stride;
            auto m=static_cast<BYTE*>(alpha.Scan0)+y*alpha.Stride;
            auto dest=reinterpret_cast<BYTE*>(pixels+y*width+offset);
            for(int x=0;x<w;x++,c+=3,m+=3,dest+=4){
                for(int k=0;k<3;k++)dest[k]=(c[k]*m[0]+127)/255;
                dest[3]=m[0];
            }
        }
        panel.UnlockBits(&src);
        mask.UnlockBits(&alpha);
        offset+=w;
    }
    return true;
}

static void draw(int level){
    DWORD start=shownAt.load();
    if(!start||GetTickCount()-start>=2000||level<1||level>10)return;
    auto app=live::field<unsigned char*>(live::image(),0x163da4);
    if(!app)return;
    auto surface=live::field<IDirectDrawSurface7*>(app,0xa4);
    if(!surface)return;
    static DWORD pixels[width*height];
    static int cached=0;
    if(cached!=level){
        Gdiplus::GdiplusStartupInput input;
        ULONG_PTR token=0;
        if(Gdiplus::GdiplusStartup(&token,&input,nullptr)!=Gdiplus::Ok)return;
        bool ok=compose(level,pixels);
        Gdiplus::GdiplusShutdown(token);
        cached=ok?level:0;
        if(!ok){shownAt.store(0);return;}
    }
    DDSURFACEDESC2 desc{};
    desc.dwSize=sizeof(desc);
    HDC dc=nullptr;
    if(FAILED(surface->GetSurfaceDesc(&desc))||FAILED(surface->GetDC(&dc)))return;
    int w=desc.dwWidth,h=desc.dwHeight;
    int size=min(MulDiv(w,9,10),MulDiv(h,width,600));
    int tall=MulDiv(size,height,width);
    BITMAPINFO info{};
    info.bmiHeader={sizeof(BITMAPINFOHEADER),width,-height,1,32,BI_RGB};
    void* bits=nullptr;
    HBITMAP bitmap=CreateDIBSection(dc,&info,DIB_RGB_COLORS,&bits,nullptr,0);
    HDC src=CreateCompatibleDC(dc);
    if(bitmap&&src){
        memcpy(bits,pixels,sizeof(pixels));
        auto old=SelectObject(src,bitmap);
        AlphaBlend(dc,(w-size)/2,h-tall-h/16,size,tall,src,0,0,width,height,
                   {AC_SRC_OVER,0,255,AC_SRC_ALPHA});
        SelectObject(src,old);
    }
    if(src)DeleteDC(src);
    if(bitmap)DeleteObject(bitmap);
    surface->ReleaseDC(dc);
}
}
