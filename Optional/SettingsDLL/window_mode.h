#pragma once

namespace windowMode {
    constexpr UINT minimizeAfterFocusLoss=WM_APP+0x48;
    constexpr UINT toggleFullscreen=WM_APP+0x49;
    constexpr UINT restoreFullscreen=WM_APP+0x4a;
    static bool borderless=false;
    static bool minimizeFullscreen=false;
    static bool fullscreenSuspended=false;
    static HWND trackedWindow=nullptr;
    static DWORD savedStyle=0;
    static bool windowActive=false;
    static bool explicitMinimize=false;
    static bool holdingPosition=false;
    static bool hasWindowPosition=false;
    static POINT windowPosition{};
    static bool cursorConfined=false;
    static RECT confinedRect{};
    static bool releasedPointer=false;
    static int showBalance=0;

    inline void restorePointer(){
        releasedPointer=false;
        while(showBalance>0){
            ShowCursor(FALSE);
            --showBalance;
        }
    }

    inline void ensureArrowVisible(){
        SetCursor(LoadCursorA(nullptr,IDC_ARROW));
        CURSORINFO current{sizeof(current)};
        if(GetCursorInfo(&current)&&!(current.flags&CURSOR_SHOWING)){
            // Balance only the visibility increments made by the extension.
            for(int i=0;i<16&&showBalance<64;++i){
                ++showBalance;
                if(ShowCursor(TRUE)>=0)break;
            }
        }
    }

    inline void showReleasedPointer(HWND hwnd){
        releasedPointer=true;
        POINT cursor{};
        if(GetCursorPos(&cursor)&&GetAncestor(WindowFromPoint(cursor),GA_ROOT)==hwnd)
            ensureArrowVisible();
    }

    inline void releaseCursor(){
        if(!cursorConfined)return;
        RECT current{};
        if(GetClipCursor(&current)&&EqualRect(&current,&confinedRect))ClipCursor(nullptr);
        cursorConfined=false;
    }

    inline HWND gameWindow(){
        auto* app=live::field<unsigned char*>(live::image(),0x163da4);
        return app?live::field<HWND>(app,0x90):nullptr;
    }

    // Borderless shares pointer and focus handling without using the framed window style.
    inline HWND desktopWindow(){
        return borderless?gameWindow():(windowActive?trackedWindow:nullptr);
    }

    inline void updateCursor(bool paused){
        const bool fullscreen=!windowActive&&(minimizeFullscreen||borderless);
        HWND hwnd=fullscreen?gameWindow():trackedWindow;
        if((!windowActive&&!fullscreen)||!IsWindowVisible(hwnd)||IsIconic(hwnd)||
           paused||GetForegroundWindow()!=hwnd){
            releaseCursor();
            if((windowActive||borderless||minimizeFullscreen)&&IsWindowVisible(hwnd)&&!IsIconic(hwnd))showReleasedPointer(hwnd);
            else restorePointer();
            return;
        }
        restorePointer();
        // Oversized render modes and non-client borders can span outputs.

        MONITORINFO monitor{sizeof(monitor)};
        RECT client{},wanted{};
        if(!GetMonitorInfoW(MonitorFromWindow(hwnd,MONITOR_DEFAULTTONEAREST),&monitor)||
           !GetClientRect(hwnd,&client)){releaseCursor();return;}
        POINT tl{client.left,client.top},br{client.right,client.bottom};
        if(!ClientToScreen(hwnd,&tl)||!ClientToScreen(hwnd,&br)){
            releaseCursor();return;
        }
        const RECT bounds{tl.x,tl.y,br.x,br.y};
        if(!IntersectRect(&wanted,&bounds,&monitor.rcMonitor)){releaseCursor();return;}
        if(fullscreen){
            // dgVoodoo uses stretched_ar. Its fullscreen HWND can temporarily
            // report the render size while it switches the monitor mode.
            wanted=monitor.rcMonitor;
            auto base=live::image();
            const int rw=live::field<int>(base,0x683be),rh=live::field<int>(base,0x683c7);
            const int w=wanted.right-wanted.left,h=wanted.bottom-wanted.top;
            if(rw>0&&rh>0){
                const int fittedW=std::min(w,MulDiv(h,rw,rh));
                const int fittedH=std::min(h,MulDiv(w,rh,rw));
                wanted.left+=(w-fittedW)/2;
                wanted.top+=(h-fittedH)/2;
                wanted.right=wanted.left+fittedW;
                wanted.bottom=wanted.top+fittedH;
            }
        }
        RECT current{};
        if(cursorConfined&&EqualRect(&wanted,&confinedRect)&&
           GetClipCursor(&current)&&EqualRect(&current,&confinedRect))return;
        if(ClipCursor(&wanted)){
            GetClipCursor(&confinedRect);
            cursorConfined=true;
        }
    }
    inline void rememberPosition(){
        RECT rect{};
        if(trackedWindow&&GetWindowRect(trackedWindow,&rect)&&!IsIconic(trackedWindow)){
            windowPosition={rect.left,rect.top};
            hasWindowPosition=true;
        }
    }

    inline void holdAcrossReset(bool windowed){
        HWND hwnd=gameWindow();
        if(!windowed||!hwnd){holdingPosition=false;return;}
        if(windowActive)rememberPosition();
        trackedWindow=hwnd;
        if(!hasWindowPosition){
            MONITORINFO monitor{sizeof(monitor)};
            if(!GetMonitorInfoW(MonitorFromWindow(hwnd,MONITOR_DEFAULTTONEAREST),&monitor))return;
            windowPosition={monitor.rcWork.left,monitor.rcWork.top};
            hasWindowPosition=true;
        }
        holdingPosition=true;
    }

    inline void releaseStyle(){
        if(windowActive)rememberPosition();
        holdingPosition=false;
        releaseCursor();
        restorePointer();
        if(windowActive&&IsWindow(trackedWindow))SetWindowLongW(trackedWindow,GWL_STYLE,savedStyle);
        windowActive=false;
    }

    inline bool attach(){
        releaseCursor();
        restorePointer();
        auto* app=live::field<unsigned char*>(live::image(),0x163da4);
        HWND hwnd=gameWindow();
        if(!app||!hwnd)return false;
        auto* surface=live::field<IDirectDrawSurface7*>(app,0xa4);
        DDSURFACEDESC2 desc{};
        desc.dwSize=sizeof(desc);
        if(!surface||FAILED(surface->GetSurfaceDesc(&desc))||!desc.dwWidth||!desc.dwHeight)return false;
        const LONG viewWidth=desc.dwWidth,viewHeight=desc.dwHeight;
        MONITORINFO monitor{sizeof(monitor)};
        if(!GetMonitorInfoW(MonitorFromWindow(hwnd,MONITOR_DEFAULTTONEAREST),&monitor))return false;
        RECT current{};
        GetWindowRect(hwnd,&current);
        auto work=monitor.rcWork;
        if(!windowActive||trackedWindow!=hwnd)savedStyle=GetWindowLongW(hwnd,GWL_STYLE);
        trackedWindow=hwnd;
        const DWORD style=(savedStyle&~(WS_POPUP|WS_MAXIMIZE|WS_THICKFRAME|WS_MAXIMIZEBOX))|
                          WS_OVERLAPPED|WS_CAPTION|WS_SYSMENU|WS_MINIMIZEBOX;
        const DWORD exStyle=GetWindowLongW(hwnd,GWL_EXSTYLE);
        RECT border{};
        if(!AdjustWindowRectEx(&border,style,FALSE,exStyle))return false;
        const LONG width=viewWidth+border.right-border.left;
        const LONG height=viewHeight+border.bottom-border.top;
        // Keep native client dimensions even when the window exceeds the
        // work area. Only adjust its position so the title bar is reachable.
        const auto origin=[](LONG preferred,LONG start,LONG end,LONG extent){
            const LONG last=std::max(start,end-extent);
            return std::clamp(preferred,start,last);
        };
        const LONG x=origin(hasWindowPosition?windowPosition.x:current.left,work.left,work.right,width);
        const LONG y=origin(hasWindowPosition?windowPosition.y:current.top,work.top,work.bottom,height);
        windowPosition={x,y};
        hasWindowPosition=true;
        holdingPosition=true;
        ClipCursor(nullptr);
        SetWindowLongW(hwnd,GWL_STYLE,style);
        windowActive=SetWindowPos(hwnd,HWND_NOTOPMOST,x,y,width,height,SWP_FRAMECHANGED|SWP_NOACTIVATE)!=FALSE;
        if(!windowActive)holdingPosition=false;
        return windowActive;
    }

    inline LRESULT message(UINT message,WPARAM param,LPARAM data){
        if(minimizeFullscreen&&(message==WM_ACTIVATEAPP||message==minimizeAfterFocusLoss)){
            HWND hwnd=gameWindow();
            if(hwnd&&IsWindowVisible(hwnd)&&!IsIconic(hwnd)){
                if(message==WM_ACTIVATEAPP&&!param)PostMessageW(hwnd,minimizeAfterFocusLoss,0,0);
                if(message==minimizeAfterFocusLoss&&GetForegroundWindow()!=hwnd){
                    fullscreenSuspended=true;
                    ShowWindow(hwnd,SW_SHOWMINNOACTIVE);
                }
            }
            if(message==minimizeAfterFocusLoss)return 1;
        }
        if(fullscreenSuspended&&((message==WM_ACTIVATEAPP&&param)||
            (message==WM_SIZE&&param==SIZE_RESTORED))){
            if(HWND hwnd=gameWindow())PostMessageW(hwnd,restoreFullscreen,0,0);
        }
        if(message==WM_WINDOWPOSCHANGING&&holdingPosition&&data&&!IsIconic(trackedWindow)){
            auto* position=reinterpret_cast<WINDOWPOS*>(data);
            if(position->hwnd==trackedWindow&&!(position->flags&(SWP_NOMOVE|SWP_HIDEWINDOW))){
                position->x=windowPosition.x;
                position->y=windowPosition.y;
            }
            return 0; // Let the normal window procedure finish the operation.
        }
        const HWND hwnd=desktopWindow();
        if(!hwnd){
            if(minimizeFullscreen&&releasedPointer&&message==WM_SETCURSOR){ensureArrowVisible();return 1;}
            if(message==WM_KILLFOCUS||message==WM_DESTROY||(message==WM_ACTIVATEAPP&&!param)||
               (message==WM_SIZE&&param==SIZE_MINIMIZED))releaseCursor();
            return 0;
        }
        if(message==WM_DESTROY||(message==WM_SIZE&&param==SIZE_MINIMIZED)){
            releaseCursor();
            restorePointer();
            return 0;
        }
        if(message==WM_KILLFOCUS||(message==WM_ACTIVATEAPP&&!param)){
            releaseCursor();
            showReleasedPointer(hwnd);
            return 0;
        }
        if(message==WM_SETCURSOR&&(releasedPointer||GetForegroundWindow()!=hwnd)){
            ensureArrowVisible();
            return 1;
        }
        if(borderless)return 0;
        if(message==WM_NCHITTEST)return DefWindowProcW(trackedWindow,message,param,data);
        if(message==WM_SYSCOMMAND){
            const auto command=param&0xfff0;
            if(command==SC_MOVE||command==SC_MINIMIZE||command==SC_RESTORE){
                holdingPosition=false;
                const bool previous=explicitMinimize;
                explicitMinimize=command==SC_MINIMIZE;
                DefWindowProcW(trackedWindow,message,param,data);
                explicitMinimize=previous;
                if(!IsIconic(trackedWindow))rememberPosition();
                holdingPosition=true;
                return 1;
            }
        }
        return 0;
    }
}



