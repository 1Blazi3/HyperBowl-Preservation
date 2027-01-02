#pragma once

namespace windowMode {
    constexpr UINT minimizeAfterFocusLoss=WM_APP+0x48;
    constexpr UINT toggleFullscreen=WM_APP+0x49;
    constexpr UINT restoreFullscreen=WM_APP+0x4a;
    static bool borderless=false;
    static HMONITOR outputMonitor=nullptr;
    static RECT borderlessRect{};
    static bool lockBounds=false;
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

    inline HWND desktopWindow(){
        return windowActive?trackedWindow:nullptr;
    }

    inline bool imageRect(HWND hwnd,int rw,int rh,RECT& bounds){
        if(rw<=0||rh<=0)return false;
        if(windowActive){
            if(!GetClientRect(hwnd,&bounds))return false;
            POINT origin{};
            if(!ClientToScreen(hwnd,&origin))return false;
            OffsetRect(&bounds,origin.x,origin.y);
        }else{
            MONITORINFO info{sizeof(info)};
            if(!GetMonitorInfoW(MonitorFromWindow(hwnd,MONITOR_DEFAULTTONEAREST),&info))return false;
            bounds=info.rcMonitor;
        }
        const int w=bounds.right-bounds.left,h=bounds.bottom-bounds.top;
        if(w<=0||h<=0)return false;
        const int fitW=std::min(w,MulDiv(h,rw,rh)),fitH=std::min(h,MulDiv(w,rh,rw));
        bounds.left+=(w-fitW)/2;
        bounds.top+=(h-fitH)/2;
        bounds.right=bounds.left+fitW;
        bounds.bottom=bounds.top+fitH;
        return fitW>0&&fitH>0;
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
        MONITORINFO monitor{sizeof(monitor)};
        RECT image{},wanted{};
        auto base=live::image();
        if(!GetMonitorInfoW(MonitorFromWindow(hwnd,MONITOR_DEFAULTTONEAREST),&monitor)||
           !imageRect(hwnd,live::field<int>(base,0x683be),live::field<int>(base,0x683c7),image)||
           !IntersectRect(&wanted,&image,&monitor.rcMonitor)){releaseCursor();return;}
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
        if(!borderless&&trackedWindow&&GetWindowRect(trackedWindow,&rect)&&!IsIconic(trackedWindow)){
            windowPosition={rect.left,rect.top};
            hasWindowPosition=true;
        }
    }

    inline bool monitorBounds(HWND hwnd,RECT& bounds){
        MONITORINFO info{sizeof(info)};
        if(!GetMonitorInfoW(outputMonitor,&info)&&
           !GetMonitorInfoW(MonitorFromWindow(hwnd,MONITOR_DEFAULTTONEAREST),&info))return false;
        bounds=info.rcMonitor;
        return true;
    }

    inline void holdAcrossReset(bool windowed,bool fake){
        lockBounds=false;
        HWND hwnd=gameWindow();
        if(fake&&hwnd){
            trackedWindow=hwnd;
            lockBounds=holdingPosition=monitorBounds(hwnd,borderlessRect);
            return;
        }
        if(!windowed||!hwnd){holdingPosition=false;return;}
        if(windowActive)rememberPosition();
        trackedWindow=hwnd;
        holdingPosition=hasWindowPosition;
    }

    inline void releaseStyle(){
        if(windowActive)rememberPosition();
        holdingPosition=lockBounds=false;
        releaseCursor();
        restorePointer();
        if(windowActive&&IsWindow(trackedWindow))SetWindowLongW(trackedWindow,GWL_STYLE,savedStyle);
        windowActive=false;
    }

    inline DWORD popupStyle(DWORD style){
        return (style&~(WS_CAPTION|WS_MAXIMIZE|WS_THICKFRAME|WS_MAXIMIZEBOX))|WS_POPUP;
    }

    inline bool attach(){
        releaseCursor();
        restorePointer();
        auto* app=live::field<unsigned char*>(live::image(),0x163da4);
        HWND hwnd=gameWindow();
        if(!app||!hwnd)return false;
        if(!windowActive||trackedWindow!=hwnd)savedStyle=GetWindowLongW(hwnd,GWL_STYLE);
        trackedWindow=hwnd;
        DWORD style=savedStyle&~(WS_MAXIMIZE|WS_THICKFRAME|WS_MAXIMIZEBOX);
        LONG x,y,width,height;
        if(borderless){
            style=popupStyle(savedStyle);
            if(!monitorBounds(hwnd,borderlessRect))return false;
            x=borderlessRect.left;
            y=borderlessRect.top;
            width=borderlessRect.right-x;
            height=borderlessRect.bottom-y;
        }else{
            style=(style&~WS_POPUP)|WS_CAPTION|WS_SYSMENU|WS_MINIMIZEBOX;
            auto* surface=live::field<IDirectDrawSurface7*>(app,0xa4);
            DDSURFACEDESC2 desc{};
            desc.dwSize=sizeof(desc);
            if(!surface||FAILED(surface->GetSurfaceDesc(&desc))||!desc.dwWidth||!desc.dwHeight)return false;
            RECT border{};
            if(!AdjustWindowRectEx(&border,style,FALSE,GetWindowLongW(hwnd,GWL_EXSTYLE)))return false;
            width=desc.dwWidth+border.right-border.left;
            height=desc.dwHeight+border.bottom-border.top;
            // Preserve the client size and keep the title bar reachable.
            POINT origin=windowPosition;
            HMONITOR target=hasWindowPosition?MonitorFromPoint(origin,MONITOR_DEFAULTTONEAREST):outputMonitor;
            MONITORINFO monitor{sizeof(monitor)};
            if(!GetMonitorInfoW(target,&monitor)&&
               !GetMonitorInfoW(MonitorFromWindow(hwnd,MONITOR_DEFAULTTONEAREST),&monitor))return false;
            auto work=monitor.rcWork;
            if(!hasWindowPosition){
                origin.x=work.left+(work.right-work.left-width)/2;
                origin.y=work.top+(work.bottom-work.top-height)/2;
            }
            x=std::clamp(origin.x,work.left,std::max(work.left,work.right-width));
            y=std::clamp(origin.y,work.top,std::max(work.top,work.bottom-height));
            windowPosition={x,y};
            hasWindowPosition=true;
        }
        lockBounds=borderless;
        holdingPosition=true;
        ClipCursor(nullptr);
        SetWindowLongW(hwnd,GWL_STYLE,style);
        windowActive=SetWindowPos(hwnd,HWND_NOTOPMOST,x,y,width,height,SWP_FRAMECHANGED|SWP_NOACTIVATE)!=FALSE;
        if(!windowActive)holdingPosition=false;
        return windowActive;
    }

    inline LRESULT message(UINT message,WPARAM param,LPARAM data){
        // Filter the proposed frame before Windows recalculates the client
        // area. Switching out of Borderless releases lockBounds first.
        if(message==WM_STYLECHANGING&&param==static_cast<WPARAM>(GWL_STYLE)&&
           data&&borderless&&lockBounds&&holdingPosition){
            auto* change=reinterpret_cast<STYLESTRUCT*>(data);
            change->styleNew=popupStyle(change->styleNew);
            return 0;
        }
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
            if(position->hwnd==trackedWindow&&!(position->flags&SWP_HIDEWINDOW)){
                if(lockBounds){
                    position->x=borderlessRect.left;
                    position->y=borderlessRect.top;
                    position->cx=borderlessRect.right-borderlessRect.left;
                    position->cy=borderlessRect.bottom-borderlessRect.top;
                }else{
                    position->x=windowPosition.x;
                    position->y=windowPosition.y;
                }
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



